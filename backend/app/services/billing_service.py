from app.config.database import db


products_collection = db["products"]


def normalize_product_name(name):

    return " ".join(name.lower().strip().split())


def find_matching_product(user_id, product_name):

    normalized_name = normalize_product_name(product_name)

    products = list(products_collection.find({
        "user_id": user_id
    }))

    matching_products = []

    for product in products:

        stored_name = normalize_product_name(
            product["product_name"]
        )

        if (
            stored_name == normalized_name
            or stored_name.rstrip("s") == normalized_name.rstrip("s")
        ):

            matching_products.append(product)

    if not matching_products:

        return {
            "success": False,
            "message": f"Product '{product_name}' was not found."
        }

    if len(matching_products) > 1:

        return {
            "success": False,
            "message": (
                f"Multiple products match '{product_name}'. "
                "Please specify the product name more clearly."
            )
        }

    return {
        "success": True,
        "product": matching_products[0]
    }


def resolve_billing_items(user_id, requested_items):

    resolved_items = []

    subtotal = 0

    for item in requested_items:

        product_name = item["product_name"]

        quantity = item["quantity"]

        if quantity <= 0:

            return {
                "success": False,
                "message": "Product quantity must be greater than zero."
            }

        # Find product in MongoDB
        result = find_matching_product(
            user_id,
            product_name
        )

        if not result["success"]:

            return result

        product = result["product"]

        # Check available stock
        if product["stock"] < quantity:

            return {
                "success": False,
                "message": (
                    f"Insufficient stock for {product['product_name']}.\n\n"
                    f"Available Stock: {product['stock']}\n"
                    f"Requested Quantity: {quantity}"
                )
            }

        # Calculate product price
        unit_price = float(product["price"])

        item_total = round(
            unit_price * quantity,
            2
        )

        resolved_items.append({

            "product_id": str(product["_id"]),

            "product_name": product["product_name"],

            "quantity": quantity,

            "unit_price": unit_price,

            "total_price": item_total

        })

        subtotal += item_total

    subtotal = round(subtotal, 2)

    return {

        "success": True,

        "items": resolved_items,

        "subtotal": subtotal,

        "message": "All billing products identified successfully."

    }