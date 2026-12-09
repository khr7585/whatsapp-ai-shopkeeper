import os

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator

from dotenv import load_dotenv

from app.config.database import db

from app.services.message_processor import process_message
from app.services.ai_message_service import (
    analyze_message,
    translate_reply
)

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


def create_twilio_response(message):

    twilio_response = MessagingResponse()
    twilio_response.message(message)

    return Response(
        content=str(twilio_response),
        media_type="application/xml",
        status_code=200
    )


@router.post("/webhook")
async def whatsapp_webhook(request: Request):

    try:

        form_data = await request.form()

        sender = form_data.get("From", "")
        message = form_data.get("Body", "").strip()

        num_media = int(form_data.get("NumMedia", "0"))

        print("\n========== INCOMING WHATSAPP MESSAGE ==========")
        print("Sender:", sender)
        print("Message:", message)
        print("Number of media files:", num_media)

        signature = request.headers.get(
            "X-Twilio-Signature",
            ""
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

        if num_media > 0:
            print("Media message received. Ignoring media.")

            if not message:
                return create_twilio_response(
                    "Currently, I can process text messages only. "
                    "Please send your request as text."
                )

        if not message:
            return create_twilio_response(
                "Please send a text message."
            )

        phone_number = sender.replace(
            "whatsapp:",
            ""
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
        # AI PROCESSING WITH RULE-BASED FALLBACK
        # ==========================================

        language = "en"
        normalized_message = message
        ai_available = False

        try:

            ai_result = await analyze_message(message)

            language = ai_result["language"]

            normalized_message = ai_result[
                "normalized_message"
            ]

            ai_available = True

            print("\n========== AI MESSAGE ANALYSIS ==========")
            print("Original Message:", message)
            print("Detected Language:", language)
            print("Normalized Message:", normalized_message)
            print("=========================================\n")

            if not ai_result["is_clear"]:

                unclear_reply = (
                    "Sorry, I couldn't understand your request. "
                    "Please provide more details."
                )

                try:
                    translated_reply = await translate_reply(
                        unclear_reply,
                        language
                    )

                    return create_twilio_response(
                        translated_reply
                    )

                except Exception as e:

                    print(
                        "Unclear Message Translation Error:",
                        str(e)
                    )

                    return create_twilio_response(
                        unclear_reply
                    )

        except Exception as e:

            print("\n========== AI FALLBACK ACTIVATED ==========")
            print("AI Message Analysis Error:", str(e))
            print("Switching to rule-based processing.")
            print("Using original message:", message)
            print("===========================================\n")

            language = "en"
            normalized_message = message
            ai_available = False

        # ==========================================
        # DETECT MESSAGE INTENT
        # ==========================================

        result = process_message(normalized_message)

        intent = result["intent"]

        reply_message = result.get(
            "response",
            "Your request has been processed."
        )

        print("\nDetected Intent:", intent)

        # ==========================================
        # RECORD SALE
        # ==========================================

        if intent == "record_sale":

            if "data" not in result:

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
        # GENERATE BILL
        # ==========================================

        elif intent == "generate_bill":

            if "data" not in result:

                print("Billing Error:", result["response"])
                reply_message = result["response"]

            else:

                billing_data = result["data"]

                resolved = resolve_billing_items(
                    user_id,
                    billing_data["items"]
                )

                if not resolved["success"]:

                    reply_message = resolved["message"]

                else:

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

                    billing_result = generate_bill(
                        user_id=user_id,
                        bill=bill_data
                    )

                    reply_message = format_bill_reply(
                        billing_result
                    )

                    print("\n========== WHATSAPP BILL RESULT ==========")
                    print(billing_result)
                    print("==========================================\n")

        # ==========================================
        # CHECK INVENTORY
        # ==========================================

        elif intent == "check_inventory":

            if "data" not in result:

                reply_message = result.get(
                    "response",
                    "Please provide a product name."
                )

            else:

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
        # LIST PRODUCTS
        # ==========================================

        elif intent == "list_products":

            inventory_result = get_all_products(user_id)

            reply_message = inventory_result["message"]

            print("\n========== PRODUCT LIST ==========")
            print(inventory_result["message"])
            print("==================================\n")

        # ==========================================
        # LOW STOCK
        # ==========================================

        elif intent == "low_stock":

            inventory_result = get_low_stock_products(user_id)

            reply_message = inventory_result["message"]

            print("\n========== LOW STOCK PRODUCTS ==========")
            print(inventory_result["message"])
            print("========================================\n")

        # ==========================================
        # TODAY'S SALES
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
        # MONTHLY SALES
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
        # TOP SELLING PRODUCT
        # ==========================================

        elif intent == "top_selling_product":

            report_result = get_top_selling_product(user_id)

            reply_message = report_result["message"]

            print("\n========== TOP SELLING PRODUCT ==========")
            print(report_result["message"])
            print("=========================================\n")

        # ==========================================
        # OTHER INTENTS
        # ==========================================

        else:

            print("\nGenerated Response:")
            print(reply_message)

        # ==========================================
        # TRANSLATE FINAL RESPONSE
        # ==========================================

        if ai_available and language != "en":

            try:

                reply_message = await translate_reply(
                    reply_message,
                    language
                )

            except Exception as e:

                print("Reply Translation Error:", str(e))

        # ==========================================
        # SEND WHATSAPP REPLY
        # ==========================================

        print("\n========== SENDING WHATSAPP REPLY ==========")
        print("Response Language:", language)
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