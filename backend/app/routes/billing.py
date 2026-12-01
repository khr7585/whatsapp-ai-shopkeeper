from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from datetime import datetime, timezone
from pymongo import ReturnDocument

from app.config.database import db, client
from app.schemas.billing import BillCreate
from app.utils.dependencies import get_current_user


router = APIRouter(
    prefix="/billing",
    tags=["Billing"]
)

bills_collection = db["bills"]
sales_collection = db["sales"]
products_collection = db["products"]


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


@router.post("/")
def create_bill(
    bill: BillCreate,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["_id"]

    product_ids = []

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
                detail="Duplicate products are not allowed. Combine their quantities."
            )

        product_ids.append(product_id)

    try:
        with client.start_session() as session:
            with session.start_transaction():

                bill_items = []
                subtotal = 0

                for item, product_id in zip(bill.items, product_ids):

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
                            detail=f"Insufficient stock for {product['product_name']}."
                        )

                    unit_price = float(product["price"])
                    item_total = round(unit_price * item.quantity, 2)

                    bill_items.append({
                        "product_id": str(product_id),
                        "product_name": product["product_name"],
                        "quantity": item.quantity,
                        "unit_price": unit_price,
                        "total_price": item_total
                    })

                    subtotal += item_total

                subtotal = round(subtotal, 2)

                if bill.discount > subtotal:
                    raise HTTPException(
                        status_code=400,
                        detail="Discount cannot exceed the subtotal."
                    )

                discount = round(bill.discount, 2)
                total_amount = round(subtotal - discount, 2)

                created_at = datetime.now(timezone.utc)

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
                            "$inc": {"stock": -item.quantity}
                        },
                        return_document=ReturnDocument.AFTER,
                        session=session
                    )

                    if not updated_product:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Insufficient stock for {bill_item['product_name']}."
                        )

                    sales_collection.insert_one(
                        {
                            "user_id": user_id,
                            "product_id": product_id,
                            "product_name": bill_item["product_name"],
                            "quantity": item.quantity,
                            "unit_price": bill_item["unit_price"],
                            "total_amount": bill_item["total_price"],
                            "payment_status": "paid",
                            "bill_number": None,
                            "created_at": created_at
                        },
                        session=session
                    )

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

                bill_data["_id"] = result.inserted_id

                bill_number = (
                    f"INV-{created_at.strftime('%Y%m%d')}-"
                    f"{str(result.inserted_id)[-6:].upper()}"
                )

                bills_collection.update_one(
                    {"_id": result.inserted_id},
                    {"$set": {"bill_number": bill_number}},
                    session=session
                )

                bill_data["bill_number"] = bill_number

                sales_collection.update_many(
                    {
                        "user_id": user_id,
                        "created_at": created_at,
                        "bill_number": None
                    },
                    {"$set": {"bill_number": bill_number}},
                    session=session
                )

        return {
            "message": "Bill generated successfully",
            "bill": format_bill(bill_data)
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate bill. Please try again."
        )


@router.get("/")
def get_bills(
    current_user: dict = Depends(get_current_user)
):
    bills = bills_collection.find(
        {"user_id": current_user["_id"]}
    ).sort("created_at", -1)

    return [format_bill(bill) for bill in bills]


@router.get("/{bill_id}")
def get_bill(
    bill_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(bill_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid bill ID"
        )

    bill = bills_collection.find_one({
        "_id": ObjectId(bill_id),
        "user_id": current_user["_id"]
    })

    if not bill:
        raise HTTPException(
            status_code=404,
            detail="Bill not found"
        )

    return format_bill(bill)