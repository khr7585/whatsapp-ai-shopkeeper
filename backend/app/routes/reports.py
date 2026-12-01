from fastapi import APIRouter, Depends, Query, HTTPException
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.config.database import db
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/reports", tags=["Reports"])

sales_collection = db["sales"]
products_collection = db["products"]

IST = ZoneInfo("Asia/Kolkata")


def get_date_range(start_date, end_date):
    today = datetime.now(IST).date()

    if not end_date:
        end_date = today

    if not start_date:
        start_date = end_date - timedelta(days=29)

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

    start_datetime = datetime.combine(
        start_date,
        time.min,
        tzinfo=IST
    ).astimezone(timezone.utc)

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=IST
    ).astimezone(timezone.utc)

    return start_datetime, end_datetime


def get_sales_filter(user_id, start_datetime, end_datetime):
    return {
        "user_id": user_id,
        "created_at": {
            "$gte": start_datetime,
            "$lt": end_datetime
        }
    }


# 1. SALES SUMMARY
@router.get("/summary")
def sales_summary(
    start_date: date = Query(None),
    end_date: date = Query(None),
    current_user=Depends(get_current_user)
):
    start_datetime, end_datetime = get_date_range(
        start_date,
        end_date
    )

    sales_filter = get_sales_filter(
        current_user["_id"],
        start_datetime,
        end_datetime
    )

    pipeline = [
        {"$match": sales_filter},
        {
            "$group": {
                "_id": None,
                "total_sales": {"$sum": 1},
                "total_revenue": {"$sum": "$total_amount"},
                "total_quantity": {"$sum": "$quantity"},
                "paid_amount": {
                    "$sum": {
                        "$cond": [
                            {"$eq": ["$payment_status", "paid"]},
                            "$total_amount",
                            0
                        ]
                    }
                },
                "pending_amount": {
                    "$sum": {
                        "$cond": [
                            {"$eq": ["$payment_status", "pending"]},
                            "$total_amount",
                            0
                        ]
                    }
                }
            }
        }
    ]

    result = list(sales_collection.aggregate(pipeline))

    if not result:
        return {
            "total_sales": 0,
            "total_revenue": 0,
            "total_quantity": 0,
            "paid_amount": 0,
            "pending_amount": 0
        }

    data = result[0]
    data.pop("_id", None)

    return data


# 2. TOP-SELLING PRODUCTS
@router.get("/top-products")
def top_products(
    start_date: date = Query(None),
    end_date: date = Query(None),
    current_user=Depends(get_current_user)
):
    start_datetime, end_datetime = get_date_range(
        start_date,
        end_date
    )

    sales_filter = get_sales_filter(
        current_user["_id"],
        start_datetime,
        end_datetime
    )

    pipeline = [
        {"$match": sales_filter},
        {
            "$group": {
                "_id": "$product_id",
                "product_name": {"$first": "$product_name"},
                "quantity_sold": {"$sum": "$quantity"},
                "total_revenue": {"$sum": "$total_amount"}
            }
        },
        {"$sort": {"quantity_sold": -1}},
        {"$limit": 10}
    ]

    results = list(sales_collection.aggregate(pipeline))

    return [
        {
            "product_id": str(item["_id"]),
            "product_name": item["product_name"],
            "quantity_sold": item["quantity_sold"],
            "total_revenue": item["total_revenue"]
        }
        for item in results
    ]


# 3. LOW-STOCK REPORT
@router.get("/low-stock")
def low_stock_report(
    current_user=Depends(get_current_user)
):
    products = list(
        products_collection.find({
            "user_id": current_user["_id"],
            "$expr": {
                "$lte": ["$stock", "$low_stock_limit"]
            }
        })
    )

    return [
        {
            "id": str(product["_id"]),
            "product_name": product.get("product_name"),
            "category": product.get("category"),
            "stock": product.get("stock", 0),
            "low_stock_limit": product.get("low_stock_limit", 0)
        }
        for product in products
    ]


# 4. PAYMENT REPORT
@router.get("/payments")
def payment_report(
    start_date: date = Query(None),
    end_date: date = Query(None),
    current_user=Depends(get_current_user)
):
    start_datetime, end_datetime = get_date_range(
        start_date,
        end_date
    )

    sales_filter = get_sales_filter(
        current_user["_id"],
        start_datetime,
        end_datetime
    )

    pipeline = [
        {"$match": sales_filter},
        {
            "$group": {
                "_id": "$payment_status",
                "count": {"$sum": 1},
                "amount": {"$sum": "$total_amount"}
            }
        }
    ]

    results = list(sales_collection.aggregate(pipeline))

    report = {
        "paid": {"count": 0, "amount": 0},
        "pending": {"count": 0, "amount": 0}
    }

    for item in results:
        status = item["_id"]

        if status in report:
            report[status] = {
                "count": item["count"],
                "amount": item["amount"]
            }

    return report