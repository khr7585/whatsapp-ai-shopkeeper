import os

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.request_validator import RequestValidator
from dotenv import load_dotenv

from app.services.message_processor import process_message

load_dotenv()

router = APIRouter(
    prefix="/whatsapp",
    tags=["WhatsApp"]
)

TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")


@router.post("/webhook")
async def whatsapp_webhook(request: Request):

    try:

        # Receive incoming WhatsApp message
        form_data = await request.form()

        sender = form_data.get("From", "")
        message = form_data.get("Body", "").strip()

        # Validate Twilio signature
        signature = request.headers.get(
            "X-Twilio-Signature", ""
        )

        validator = RequestValidator(
            TWILIO_AUTH_TOKEN
        )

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

        print("\n========== WHATSAPP MESSAGE ==========")

        print("Sender:", sender)
        print("Message:", message)

        # Process incoming message
        result = process_message(message)

        print("\nDetected Intent:", result["intent"])

        if "data" in result:

            print("Extracted Data:", result["data"])

        print("\nGenerated Response:")
        print(result["response"])

        print("======================================\n")

        # Return HTTP 200 to Twilio.
        # Custom WhatsApp replies are not sent in this trial flow.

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