from app.config.database import db
from app.services.report_service import (
    generate_sales_summary,
    get_top_selling_product
)

user = db["users"].find_one({
    "phone_number": "+917032435244"
})

if not user:
    print("Shopkeeper not found!")
else:

    user_id = user["_id"]

    print("\n========== TODAY'S REPORT ==========")
    print(generate_sales_summary(user_id, "today")["message"])

    print("\n========== MONTHLY REPORT ==========")
    print(generate_sales_summary(user_id, "monthly")["message"])

    print("\n========== TOP SELLING PRODUCT ==========")
    print(get_top_selling_product(user_id)["message"])