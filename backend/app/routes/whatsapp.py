import os

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.request_validator import RequestValidator
from dotenv import load_dotenv

from app.config.database import db

from app.services.message_processor import process_message
from app.services.sale_service import record_whatsapp_sale

from app.services.inventory_service import (
    check_product_stock,
    get_all_products,
    get_low_stock_products
)

from app.services.report_service import (
    generate_sales_summary,
    get_top_selling_product
)

from app.services.billing_service import (
    resolve_billing_items,
    generate_bill
)

from app.schemas.billing import BillCreate


load_dotenv()

router = APIRouter(
    prefix="/whatsapp",
    tags=["WhatsApp"]
)

users_collection = db["users"]

TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")


@router.post("/webhook")
async def whatsapp_webhook(request: Request):

    try:

        # ==========================================
        # 1. RECEIVE INCOMING WHATSAPP MESSAGE
        # ==========================================

        form_data = await request.form()

        sender = form_data.get("From", "")
        message = form_data.get("Body", "").strip()

        print("\n========== INCOMING WHATSAPP MESSAGE ==========")
        print("Sender:", sender)
        print("Message:", message)

        # ==========================================
        # 2. VALIDATE TWILIO SIGNATURE
        # ==========================================

        signature = request.headers.get(
            "X-Twilio-Signature", ""
        )

        if not TWILIO_AUTH_TOKEN:

            raise HTTPException(
                status_code=500,
                detail="Twilio authentication token is missing"
            )

        validator = RequestValidator(TWILIO_AUTH_TOKEN)

        is_valid = validator.validate(
            str(request.url),
            dict(form_data),
            signature
        )

        if not is_valid:

            raise HTTPException(
                status_code=403,
                detail="Invalid Twilio signature"
            )

        print("Twilio Signature: Valid")

        # ==========================================
        # 3. IDENTIFY SHOPKEEPER
        # ==========================================

        phone_number = sender.replace(
            "whatsapp:", ""
        ).strip()

        shopkeeper = users_collection.find_one({
            "phone_number": phone_number
        })

        if not shopkeeper:

            print("Shopkeeper account not found!")

            return Response(
                content="WhatsApp number is not registered.",
                status_code=200
            )

        user_id = shopkeeper["_id"]

        print("Shopkeeper Found:", shopkeeper["name"])
        print("Shopkeeper User ID:", user_id)

        # ==========================================
        # 4. PROCESS MESSAGE
        # ==========================================

        result = process_message(message)

        intent = result["intent"]

        print("\nDetected Intent:", intent)

        # ==========================================
        # 5. HANDLE SALE RECORDING
        # ==========================================

        if intent == "record_sale":

            if "data" not in result:

                print("\nGenerated Response:")
                print(result["response"])

            else:

                sale_data = result["data"]

                sale_result = record_whatsapp_sale(
                    user_id=user_id,
                    product_name=sale_data["product"],
                    quantity=sale_data["quantity"],
                    message_amount=sale_data["total_amount"]
                )

                print("\n========== SALE RESULT ==========")
                print(sale_result["message"])
                print("=================================\n")

        # ==========================================
        # 6. HANDLE BILL GENERATION
        # ==========================================

        elif intent == "generate_bill":

            if "data" not in result:

                print("\n========== BILLING ERROR ==========")
                print(result["response"])
                print("===================================\n")

            else:

                billing_data = result["data"]

                # Resolve product names into MongoDB IDs
                resolved = resolve_billing_items(
                    user_id,
                    billing_data["items"]
                )

                if not resolved["success"]:

                    print("\n========== BILLING ERROR ==========")
                    print(resolved["message"])
                    print("===================================\n")

                else:

                    # Prepare bill request
                    bill_data = BillCreate(
                        customer_name=billing_data["customer_name"],
                        customer_phone=billing_data["customer_phone"],
                        items=[
                            {
                                "product_id": item["product_id"],
                                "quantity": item["quantity"]
                            }
                            for item in resolved["items"]
                        ],
                        discount=billing_data["discount"]
                    )

                    # Generate bill using existing billing service
                    billing_result = generate_bill(
                        user_id=user_id,
                        bill=bill_data
                    )

                    print("\n========== WHATSAPP BILL RESULT ==========")
                    print(billing_result)
                    print("==========================================\n")

        # ==========================================
        # 7. HANDLE INVENTORY CHECK
        # ==========================================

        elif intent == "check_inventory":

            product_name = result["data"]["product"]

            inventory_result = check_product_stock(
                user_id,
                product_name
            )

            print("\n========== INVENTORY RESULT ==========")
            print(inventory_result["message"])
            print("======================================\n")

        # ==========================================
        # 8. HANDLE ALL PRODUCTS
        # ==========================================

        elif intent == "list_products":

            inventory_result = get_all_products(user_id)

            print("\n========== PRODUCT LIST ==========")
            print(inventory_result["message"])
            print("==================================\n")

        # ==========================================
        # 9. HANDLE LOW STOCK PRODUCTS
        # ==========================================

        elif intent == "low_stock":

            inventory_result = get_low_stock_products(user_id)

            print("\n========== LOW STOCK PRODUCTS ==========")
            print(inventory_result["message"])
            print("========================================\n")

        # ==========================================
        # 10. HANDLE TODAY'S SALES REPORT
        # ==========================================

        elif intent == "today_sales":

            report_result = generate_sales_summary(
                user_id,
                "today"
            )

            print("\n========== TODAY'S SALES REPORT ==========")
            print(report_result["message"])
            print("==========================================\n")

        # ==========================================
        # 11. HANDLE MONTHLY SALES REPORT
        # ==========================================

        elif intent == "monthly_sales":

            report_result = generate_sales_summary(
                user_id,
                "monthly"
            )

            print("\n========== MONTHLY SALES REPORT ==========")
            print(report_result["message"])
            print("==========================================\n")

        # ==========================================
        # 12. HANDLE TOP-SELLING PRODUCT
        # ==========================================

        elif intent == "top_selling_product":

            report_result = get_top_selling_product(user_id)

            print("\n========== TOP SELLING PRODUCT ==========")
            print(report_result["message"])
            print("=========================================\n")

        # ==========================================
        # 13. HANDLE OTHER INTENTS
        # ==========================================

        else:

            print("\nGenerated Response:")
            print(result["response"])

        # ==========================================
        # 14. RETURN SUCCESS RESPONSE TO TWILIO
        # ==========================================

        # Currently, processing results are displayed
        # in the backend terminal.
        # WhatsApp reply integration will be handled separately.

        return Response(
            content="Message processed successfully",
            status_code=200
        )

    except HTTPException:
        raise

    except Exception as e:

        print("WhatsApp Webhook Error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to process WhatsApp message"
        )