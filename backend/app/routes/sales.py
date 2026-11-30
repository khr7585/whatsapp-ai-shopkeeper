from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from datetime import datetime, timezone,timedelta
from zoneinfo import ZoneInfo
from pymongo import ReturnDocument

from app.config.database import db, client
from app.schemas.sale import SaleCreate
from app.utils.dependencies import get_current_user


router = APIRouter(
    prefix="/sales",
    tags=["Sales"]
)

sales_collection = db["sales"]
products_collection = db["products"]


def format_sale(sale):
    return {
        "id": str(sale["_id"]),
        "product_id": str(sale["product_id"]),
        "product_name": sale["product_name"],
        "quantity": sale["quantity"],
        "unit_price": sale["unit_price"],
        "total_amount": sale["total_amount"],
        "payment_status": sale["payment_status"],
        "created_at": sale["created_at"].isoformat()
    }


@router.post("/")
def create_sale(
    sale: SaleCreate,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(sale.product_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid product ID"
        )

    product_id = ObjectId(sale.product_id)
    user_id = current_user["_id"]

    try:
        with client.start_session() as session:
            with session.start_transaction():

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
                        detail="Product not found"
                    )

                if product["stock"] < sale.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail="Insufficient stock"
                    )

                updated_product = products_collection.find_one_and_update(
                    {
                        "_id": product_id,
                        "user_id": user_id,
                        "stock": {"$gte": sale.quantity}
                    },
                    {
                        "$inc": {"stock": -sale.quantity}
                    },
                    return_document=ReturnDocument.AFTER,
                    session=session
                )

                if not updated_product:
                    raise HTTPException(
                        status_code=400,
                        detail="Insufficient stock"
                    )

                unit_price = product["price"]
                total_amount = unit_price * sale.quantity

                sale_data = {
                    "user_id": user_id,
                    "product_id": product_id,
                    "product_name": product["product_name"],
                    "quantity": sale.quantity,
                    "unit_price": unit_price,
                    "total_amount": total_amount,
                    "payment_status": sale.payment_status,
                    "created_at": datetime.now(timezone.utc)
                }

                result = sales_collection.insert_one(
                    sale_data,
                    session=session
                )

                sale_data["_id"] = result.inserted_id

        return {
            "message": "Sale recorded successfully",
            "sale": format_sale(sale_data)
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to record sale: {str(e)}"
        )


@router.get("/")
def get_sales(
    current_user: dict = Depends(get_current_user)
):
    sales = sales_collection.find(
        {"user_id": current_user["_id"]}
    ).sort("created_at", -1)

    return [format_sale(sale) for sale in sales]


@router.get("/today")
def get_today_sales(
    current_user: dict = Depends(get_current_user)
):
    india_timezone = ZoneInfo("Asia/Kolkata")

    now = datetime.now(india_timezone)

    start_of_day = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    end_of_day = start_of_day + timedelta(days=1)
    # end_of_day = start_of_day.replace(
    #     hour=0
    # ) + __import__("datetime").timedelta(days=1)

    start_utc = start_of_day.astimezone(timezone.utc)
    end_utc = end_of_day.astimezone(timezone.utc)

    sales = sales_collection.find({
        "user_id": current_user["_id"],
        "created_at": {
            "$gte": start_utc,
            "$lt": end_utc
        }
    }).sort("created_at", -1)

    return [format_sale(sale) for sale in sales]


@router.get("/monthly")
def get_monthly_sales(
    current_user: dict = Depends(get_current_user)
):
    india_timezone = ZoneInfo("Asia/Kolkata")

    now = datetime.now(india_timezone)

    start_of_month = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    if now.month == 12:
        next_month = start_of_month.replace(
            year=now.year + 1,
            month=1
        )
    else:
        next_month = start_of_month.replace(
            month=now.month + 1
        )

    start_utc = start_of_month.astimezone(timezone.utc)
    end_utc = next_month.astimezone(timezone.utc)

    sales = sales_collection.find({
        "user_id": current_user["_id"],
        "created_at": {
            "$gte": start_utc,
            "$lt": end_utc
        }
    }).sort("created_at", -1)

    return [format_sale(sale) for sale in sales]


@router.get("/{sale_id}")
def get_sale(
    sale_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(sale_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid sale ID"
        )

    sale = sales_collection.find_one({
        "_id": ObjectId(sale_id),
        "user_id": current_user["_id"]
    })

    if not sale:
        raise HTTPException(
            status_code=404,
            detail="Sale not found"
        )

    return format_sale(sale)