from datetime import datetime, timezone

from pymongo import ReturnDocument
from bson import ObjectId

from app.config.database import db, client


products_collection = db["products"]
sales_collection = db["sales"]


def record_whatsapp_sale(
    user_id,
    product_name,
    quantity,
    message_amount
):

    # Find products belonging to this shopkeeper
    products = list(products_collection.find({
        "user_id": user_id
    }))

    # Match product name
    normalized_name = product_name.lower().strip()

    matching_products = []

    for product in products:

        stored_name = product["product_name"].lower().strip()

        # Support simple singular/plural variations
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
            "message": "Multiple matching products found. Please specify the product more clearly."
        }

    product = matching_products[0]
    product_id = product["_id"]

    # Validate stock
    if product["stock"] < quantity:
        return {
            "success": False,
            "message": (
                f"Insufficient stock!\n"
                f"Available stock: {product['stock']}\n"
                f"Requested quantity: {quantity}"
            )
        }

    # Calculate amount using stored product price
    unit_price = float(product["price"])
    total_amount = round(unit_price * quantity, 2)

    # Validate amount supplied in WhatsApp message
    if abs(total_amount - float(message_amount)) > 0.01:
        return {
            "success": False,
            "message": (
                "Sale amount does not match the product price.\n\n"
                f"Product: {product['product_name']}\n"
                f"Unit Price: ₹{unit_price:.2f}\n"
                f"Quantity: {quantity}\n"
                f"Expected Total: ₹{total_amount:.2f}\n"
                f"Message Amount: ₹{message_amount:.2f}\n\n"
                "Please verify the sale details."
            )
        }

    try:

        with client.start_session() as session:

            with session.start_transaction():

                # Atomically reduce stock
                updated_product = products_collection.find_one_and_update(
                    {
                        "_id": product_id,
                        "user_id": user_id,
                        "stock": {"$gte": quantity}
                    },
                    {
                        "$inc": {
                            "stock": -quantity
                        }
                    },
                    return_document=ReturnDocument.AFTER,
                    session=session
                )

                if not updated_product:
                    raise ValueError(
                        "Insufficient stock or product no longer available."
                    )

                # Create sale record
                sale_data = {
                    "user_id": user_id,
                    "product_id": product_id,
                    "product_name": product["product_name"],
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "total_amount": total_amount,
                    "payment_status": "paid",
                    "created_at": datetime.now(timezone.utc),
                    "source": "whatsapp"
                }

                result = sales_collection.insert_one(
                    sale_data,
                    session=session
                )

                sale_id = str(result.inserted_id)

        return {
            "success": True,
            "message": (
                "Sale recorded successfully!\n\n"
                f"Product: {product['product_name']}\n"
                f"Quantity Sold: {quantity}\n"
                f"Unit Price: ₹{unit_price:.2f}\n"
                f"Total Amount: ₹{total_amount:.2f}\n"
                f"Remaining Stock: {updated_product['stock']}\n\n"
                f"Sale ID: {sale_id}"
            )
        }

    except ValueError as e:

        return {
            "success": False,
            "message": str(e)
        }

    except Exception as e:

        print("Sale Recording Error:", str(e))

        return {
            "success": False,
            "message": "Unable to record sale. Please try again."
        }