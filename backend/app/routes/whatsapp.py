import os

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.twiml.messaging_response import MessagingResponse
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


# ==========================================
# FORMAT BILL REPLY
# ==========================================

def format_bill_reply(billing_result):

    bill = billing_result["bill"]

    message = "✅ BILL GENERATED SUCCESSFULLY!\n\n"

    message += f"Invoice: {bill['bill_number']}\n"

    message += (
        f"Customer: "
        f"{bill.get('customer_name') or 'Walk-in Customer'}\n\n"
    )

    message += "ITEMS:\n"

    for index, item in enumerate(bill["items"], start=1):

        message += (
            f"{index}. {item['product_name']} - "
            f"{item['quantity']} x ₹{item['unit_price']:.2f} "
            f"= ₹{item['total_price']:.2f}\n"
        )

    message += "\n"

    message += f"Subtotal: ₹{bill['subtotal']:.2f}\n"

    message += f"Discount: ₹{bill['discount']:.2f}\n"

    message += f"Total Amount: ₹{bill['total_amount']:.2f}\n\n"

    message += "Thank you! 🙏"

    return message


# ==========================================
# CREATE TWILIO WHATSAPP RESPONSE
# ==========================================

def create_twilio_response(message):

    twilio_response = MessagingResponse()

    twilio_response.message(message)

    return Response(
        content=str(twilio_response),
        media_type="application/xml",
        status_code=200
    )


# ==========================================
# WHATSAPP WEBHOOK
# ==========================================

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

            return create_twilio_response(
                "Your WhatsApp number is not registered. "
                "Please register your account first."
            )

        user_id = shopkeeper["_id"]

        print("Shopkeeper Found:", shopkeeper["name"])
        print("Shopkeeper User ID:", user_id)

        # ==========================================
        # 4. PROCESS MESSAGE
        # ==========================================

        result = process_message(message)

        intent = result["intent"]

        reply_message = result.get(
            "response",
            "Your request has been processed."
        )

        print("\nDetected Intent:", intent)

        # ==========================================
        # 5. HANDLE SALE RECORDING
        # ==========================================

        if intent == "record_sale":

            if "data" not in result:

                print("\nGenerated Response:")
                print(result["response"])

                reply_message = result["response"]

            else:

                sale_data = result["data"]

                sale_result = record_whatsapp_sale(
                    user_id=user_id,
                    product_name=sale_data["product"],
                    quantity=sale_data["quantity"],
                    message_amount=sale_data["total_amount"]
                )

                reply_message = sale_result["message"]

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

                reply_message = result["response"]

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

                    reply_message = resolved["message"]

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

                    # Generate bill

                    billing_result = generate_bill(
                        user_id=user_id,
                        bill=bill_data
                    )

                    # Format bill for WhatsApp

                    reply_message = format_bill_reply(
                        billing_result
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

            reply_message = inventory_result["message"]

            print("\n========== INVENTORY RESULT ==========")
            print(inventory_result["message"])
            print("======================================\n")

        # ==========================================
        # 8. HANDLE ALL PRODUCTS
        # ==========================================

        elif intent == "list_products":

            inventory_result = get_all_products(user_id)

            reply_message = inventory_result["message"]

            print("\n========== PRODUCT LIST ==========")
            print(inventory_result["message"])
            print("==================================\n")

        # ==========================================
        # 9. HANDLE LOW STOCK PRODUCTS
        # ==========================================

        elif intent == "low_stock":

            inventory_result = get_low_stock_products(user_id)

            reply_message = inventory_result["message"]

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

            reply_message = report_result["message"]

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

            reply_message = report_result["message"]

            print("\n========== MONTHLY SALES REPORT ==========")
            print(report_result["message"])
            print("==========================================\n")

        # ==========================================
        # 12. HANDLE TOP-SELLING PRODUCT
        # ==========================================

        elif intent == "top_selling_product":

            report_result = get_top_selling_product(user_id)

            reply_message = report_result["message"]

            print("\n========== TOP SELLING PRODUCT ==========")
            print(report_result["message"])
            print("=========================================\n")

        # ==========================================
        # 13. HANDLE OTHER INTENTS
        # ==========================================

        else:

            print("\nGenerated Response:")
            print(reply_message)

        # ==========================================
        # 14. SEND AUTOMATIC WHATSAPP REPLY
        # ==========================================

        print("\n========== SENDING WHATSAPP REPLY ==========")
        print(reply_message)
        print("============================================\n")

        return create_twilio_response(reply_message)

    except HTTPException:

        raise

    except Exception as e:

        print("WhatsApp Webhook Error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to process WhatsApp message"
        )