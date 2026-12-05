import os

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.request_validator import RequestValidator
from dotenv import load_dotenv

from app.config.database import db
from app.services.message_processor import process_message
from app.services.sale_service import record_whatsapp_sale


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

        # Receive incoming WhatsApp message
        form_data = await request.form()

        sender = form_data.get("From", "")
        message = form_data.get("Body", "").strip()

        print("\n========== INCOMING WHATSAPP MESSAGE ==========")
        print("Sender:", sender)
        print("Message:", message)

        # Validate Twilio signature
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

        # Identify shopkeeper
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

        # Process message
        result = process_message(message)

        print("\nDetected Intent:", result["intent"])

        # Handle sale recording
        if result["intent"] == "record_sale":

            if "data" not in result:

                print("\nGenerated Response:")
                print(result["response"])

                return Response(
                    content="Message processed successfully",
                    status_code=200
                )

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

        else:

            print("\nGenerated Response:")
            print(result["response"])

        # Custom dynamic WhatsApp replies are not available
        # through the current Twilio free trial flow.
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