import os
import json

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response

from twilio.rest import Client
from twilio.request_validator import RequestValidator

from dotenv import load_dotenv

load_dotenv()

router = APIRouter(
    prefix="/whatsapp",
    tags=["WhatsApp"]
)

# Twilio credentials
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

TWILIO_WHATSAPP_NUMBER = os.getenv(
    "TWILIO_WHATSAPP_NUMBER"
)

TWILIO_CONTENT_SID = os.getenv(
    "TWILIO_CONTENT_SID"
)

# Initialize Twilio client
client = Client(
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN
)


@router.post("/webhook")
async def whatsapp_webhook(request: Request):

    try:

        # Receive incoming form data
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
            form_data,
            signature
        )

        if not is_valid:

            raise HTTPException(
                status_code=403,
                detail="Invalid Twilio signature"
            )

        print("Incoming WhatsApp Message:", message)
        print("Sender:", sender)

        # Check Content SID
        if not TWILIO_CONTENT_SID:

            raise HTTPException(
                status_code=500,
                detail="Twilio Content SID is missing"
            )

        # Send WhatsApp message using Content Template
        client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            to=sender,
            content_sid=TWILIO_CONTENT_SID
        )

        print("WhatsApp Template Message Sent Successfully!")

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