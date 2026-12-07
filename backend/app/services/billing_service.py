from app.config.database import db, client

from bson import ObjectId

from datetime import datetime, timezone

from pymongo import ReturnDocument

from fastapi import HTTPException

from app.schemas.billing import BillCreate


products_collection = db["products"]
bills_collection = db["bills"]
sales_collection = db["sales"]


# ==========================================
# 1. NORMALIZE PRODUCT NAME
# ==========================================

def normalize_product_name(name):

    return " ".join(name.lower().strip().split())


# ==========================================
# 2. FIND MATCHING PRODUCT
# ==========================================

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


# ==========================================
# 3. RESOLVE BILLING ITEMS
# ==========================================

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

        result = find_matching_product(
            user_id,
            product_name
        )

        if not result["success"]:

            return result

        product = result["product"]

        if product["stock"] < quantity:

            return {
                "success": False,
                "message": (
                    f"Insufficient stock for {product['product_name']}.\n\n"
                    f"Available Stock: {product['stock']}\n"
                    f"Requested Quantity: {quantity}"
                )
            }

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


# ==========================================
# 4. FORMAT BILL
# ==========================================

def format_bill(bill):

    return {

        "id": str(bill["_id"]),

        "bill_number": bill["bill_number"],

        "customer_name": bill.get("customer_name"),

        "customer_phone": bill.get("customer_phone"),

        "items": bill["items"],

        "subtotal": bill["subtotal"],

        "discount": bill["discount"],

        "total_amount": bill["total_amount"],

        "created_at": bill["created_at"].isoformat()

    }


# ==========================================
# 5. GENERATE BILL
# ==========================================

def generate_bill(user_id, bill: BillCreate):

    product_ids = []

    # --------------------------------------
    # Validate product IDs
    # --------------------------------------

    for item in bill.items:

        if not ObjectId.is_valid(item.product_id):

            raise HTTPException(
                status_code=400,
                detail=f"Invalid product ID: {item.product_id}"
            )

        product_id = ObjectId(item.product_id)

        if product_id in product_ids:

            raise HTTPException(
                status_code=400,
                detail="Duplicate products are not allowed."
            )

        product_ids.append(product_id)

    try:

        with client.start_session() as session:

            with session.start_transaction():

                bill_items = []

                subtotal = 0

                # --------------------------------------
                # Validate products and calculate prices
                # --------------------------------------

                for item, product_id in zip(
                    bill.items,
                    product_ids
                ):

                    product = products_collection.find_one(
                        {
                            "_id": product_id,
                            "user_id": user_id
                        },
                        session=session
                    )

                    if not product:

                        raise HTTPException(
                            status_code=404,
                            detail="One or more products were not found."
                        )

                    if product["stock"] < item.quantity:

                        raise HTTPException(
                            status_code=400,
                            detail=(
                                f"Insufficient stock for "
                                f"{product['product_name']}."
                            )
                        )

                    unit_price = float(product["price"])

                    item_total = round(
                        unit_price * item.quantity,
                        2
                    )

                    bill_items.append({

                        "product_id": str(product_id),

                        "product_name": product["product_name"],

                        "quantity": item.quantity,

                        "unit_price": unit_price,

                        "total_price": item_total

                    })

                    subtotal += item_total

                subtotal = round(subtotal, 2)

                # --------------------------------------
                # Validate discount
                # --------------------------------------

                if bill.discount > subtotal:

                    raise HTTPException(
                        status_code=400,
                        detail="Discount cannot exceed subtotal."
                    )

                discount = round(bill.discount, 2)

                total_amount = round(
                    subtotal - discount,
                    2
                )

                created_at = datetime.now(timezone.utc)

                # --------------------------------------
                # Reduce inventory safely
                # --------------------------------------

                for item, product_id, bill_item in zip(
                    bill.items,
                    product_ids,
                    bill_items
                ):

                    updated_product = products_collection.find_one_and_update(

                        {
                            "_id": product_id,
                            "user_id": user_id,
                            "stock": {"$gte": item.quantity}
                        },

                        {
                            "$inc": {
                                "stock": -item.quantity
                            }
                        },

                        return_document=ReturnDocument.AFTER,

                        session=session

                    )

                    if not updated_product:

                        raise HTTPException(
                            status_code=400,
                            detail=(
                                f"Insufficient stock for "
                                f"{bill_item['product_name']}."
                            )
                        )

                # --------------------------------------
                # Insert bill
                # --------------------------------------

                bill_data = {

                    "user_id": user_id,

                    "bill_number": "",

                    "customer_name": bill.customer_name,

                    "customer_phone": bill.customer_phone,

                    "items": bill_items,

                    "subtotal": subtotal,

                    "discount": discount,

                    "total_amount": total_amount,

                    "created_at": created_at

                }

                result = bills_collection.insert_one(
                    bill_data,
                    session=session
                )

                bill_number = (
                    f"INV-{created_at.strftime('%Y%m%d')}-"
                    f"{str(result.inserted_id)[-6:].upper()}"
                )

                bills_collection.update_one(

                    {
                        "_id": result.inserted_id
                    },

                    {
                        "$set": {
                            "bill_number": bill_number
                        }
                    },

                    session=session

                )

                # --------------------------------------
                # Insert sales records
                # --------------------------------------

                sales_documents = []

                for item, product_id, bill_item in zip(
                    bill.items,
                    product_ids,
                    bill_items
                ):

                    sales_documents.append({

                        "user_id": user_id,

                        "product_id": product_id,

                        "product_name": bill_item["product_name"],

                        "quantity": item.quantity,

                        "unit_price": bill_item["unit_price"],

                        "total_amount": bill_item["total_price"],

                        "payment_status": "paid",

                        "bill_number": bill_number,

                        "created_at": created_at

                    })

                sales_collection.insert_many(
                    sales_documents,
                    session=session
                )

                bill_data["_id"] = result.inserted_id

                bill_data["bill_number"] = bill_number

        return {

            "message": "Bill generated successfully",

            "bill": format_bill(bill_data)

        }

    except HTTPException:

        raise

    except Exception as e:

        print("Billing Service Error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to generate bill. Please try again."
        )