from app.config.database import db


products_collection = db["products"]


def check_product_stock(user_id, product_name):

    product_name = product_name.lower().strip()

    products = list(products_collection.find({
        "user_id": user_id
    }))

    matching_products = []

    for product in products:

        stored_name = product["product_name"].lower().strip()

        if (
            stored_name == product_name
            or stored_name.rstrip("s") == product_name.rstrip("s")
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
            "message": "Multiple matching products found. Please specify the product name."
        }

    product = matching_products[0]

    stock = product["stock"]

    if stock > 0:
        availability = "Available"
    else:
        availability = "Out of stock"

    return {
        "success": True,
        "message": (
            f"Product: {product['product_name']}\n"
            f"Available Stock: {stock}\n"
            f"Price: ₹{product['price']:.2f}\n"
            f"Status: {availability}"
        )
    }


def get_all_products(user_id):

    products = products_collection.find({
        "user_id": user_id
    })

    products = list(products)

    if not products:

        return {
            "success": True,
            "message": "You haven't added any products yet."
        }

    response = "Your Products:\n\n"

    for index, product in enumerate(products, start=1):

        response += (
            f"{index}. {product['product_name']}\n"
            f"   Price: ₹{product['price']:.2f}\n"
            f"   Stock: {product['stock']}\n\n"
        )

    return {
        "success": True,
        "message": response.strip()
    }


def get_low_stock_products(user_id):

    products = products_collection.find({
        "user_id": user_id,
        "$expr": {
            "$lte": ["$stock", "$low_stock_limit"]
        }
    })

    products = list(products)

    if not products:

        return {
            "success": True,
            "message": "Great! You have no low-stock products."
        }

    response = "Low Stock Alert!\n\n"

    for index, product in enumerate(products, start=1):

        response += (
            f"{index}. {product['product_name']}\n"
            f"   Available Stock: {product['stock']}\n"
            f"   Minimum Stock Limit: {product['low_stock_limit']}\n\n"
        )

    return {
        "success": True,
        "message": response.strip()
    }