from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from app.config.database import db


sales_collection = db["sales"]

INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_date_range(period):
    now = datetime.now(INDIA_TIMEZONE)

    if period == "today":
        start_date = datetime.combine(
            now.date(),
            time.min,
            tzinfo=INDIA_TIMEZONE
        )

        end_date = datetime.combine(
            now.date(),
            time.max,
            tzinfo=INDIA_TIMEZONE
        )

    elif period == "monthly":
        start_date = datetime(
            now.year,
            now.month,
            1,
            tzinfo=INDIA_TIMEZONE
        )

        if now.month == 12:
            end_date = datetime(
                now.year + 1,
                1,
                1,
                tzinfo=INDIA_TIMEZONE
            )
        else:
            end_date = datetime(
                now.year,
                now.month + 1,
                1,
                tzinfo=INDIA_TIMEZONE
            )

    else:
        raise ValueError("Invalid report period")

    return (
        start_date.astimezone(timezone.utc),
        end_date.astimezone(timezone.utc)
    )


def generate_sales_summary(user_id, period):

    start_date, end_date = get_date_range(period)

    sales = list(
        sales_collection.find({
            "user_id": user_id,
            "created_at": {
                "$gte": start_date,
                "$lt": end_date
            }
        })
    )

    if not sales:
        return {
            "success": True,
            "message": "No sales recorded for this period."
        }

    total_sales = len(sales)

    total_amount = sum(
        float(sale.get("total_amount", 0))
        for sale in sales
    )

    paid_amount = sum(
        float(sale.get("total_amount", 0))
        for sale in sales
        if sale.get("payment_status") == "paid"
    )

    pending_amount = sum(
        float(sale.get("total_amount", 0))
        for sale in sales
        if sale.get("payment_status") == "pending"
    )

    total_items = sum(
        int(sale.get("quantity", 0))
        for sale in sales
    )

    period_name = (
        "Today's"
        if period == "today"
        else "This Month's"
    )

    message = (
        f"{period_name} Sales Report\n\n"
        f"Total Sales: {total_sales}\n"
        f"Items Sold: {total_items}\n"
        f"Total Sales Amount: Rs. {total_amount:.2f}\n"
        f"Amount Received: Rs. {paid_amount:.2f}\n"
        f"Pending Amount: Rs. {pending_amount:.2f}"
    )

    return {
        "success": True,
        "message": message
    }


def get_top_selling_product(user_id):

    pipeline = [
        {
            "$match": {
                "user_id": user_id
            }
        },
        {
            "$group": {
                "_id": "$product_name",
                "total_quantity": {
                    "$sum": "$quantity"
                },
                "total_revenue": {
                    "$sum": "$total_amount"
                }
            }
        },
        {
            "$sort": {
                "total_quantity": -1
            }
        },
        {
            "$limit": 1
        }
    ]

    result = list(
        sales_collection.aggregate(pipeline)
    )

    if not result:
        return {
            "success": True,
            "message": "No sales records available yet."
        }

    product = result[0]

    message = (
        "Top Selling Product\n\n"
        f"Product: {product['_id']}\n"
        f"Quantity Sold: {product['total_quantity']}\n"
        f"Total Revenue: Rs. {product['total_revenue']:.2f}"
    )

    return {
        "success": True,
        "message": message
    }