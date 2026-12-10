import os
import secrets
import logging
import json
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import ASCENDING
from twilio.rest import Client

from app.config.database import db


# ==========================================
# CONFIGURATION
# ==========================================

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL")
TWILIO_CONTENT_SID = os.getenv("TWILIO_CONTENT_SID")
TOKEN_EXPIRY_MINUTES = 15


# ==========================================
# MONGODB COLLECTIONS
# ==========================================

tokens_collection = db["invoice_tokens"]
delivery_collection = db["invoice_deliveries"]


# ==========================================
# CREATE TTL INDEX
# ==========================================

tokens_collection.create_index(
    [("expires_at", ASCENDING)],
    expireAfterSeconds=0
)
delivery_collection.create_index(
    [("twilio_message_sid", ASCENDING)],
    unique=True,
    sparse=True
)

delivery_collection.create_index(
    [
        ("user_id", ASCENDING),
        ("bill_id", ASCENDING),
        ("created_at", -1)
    ]
)

# ==========================================
# TWILIO CLIENT
# ==========================================

def get_twilio_client():

    if not all([
        TWILIO_ACCOUNT_SID,
        TWILIO_AUTH_TOKEN,
        TWILIO_WHATSAPP_NUMBER
    ]):
        raise ValueError(
            "Twilio environment variables are missing."
        )

    return Client(
        TWILIO_ACCOUNT_SID,
        TWILIO_AUTH_TOKEN
    )


# ==========================================
# NORMALIZE CUSTOMER PHONE NUMBER
# ==========================================

def normalize_customer_phone(phone):

    if not phone:
        raise ValueError(
            "Customer WhatsApp number is missing."
        )

    phone = str(phone).strip()

    # Remove spaces and common separators.
    phone = (
        phone
        .replace(" ", "")
        .replace("-", "")
        .replace("(", "")
        .replace(")", "")
    )

    # Already contains India's country code.
    if phone.startswith("+91"):

        phone = phone

    # Starts with 91 but does not contain +.
    elif phone.startswith("91") and len(phone) == 12:

        phone = "+" + phone

    # Indian 10-digit mobile number.
    elif len(phone) == 10 and phone.isdigit():

        phone = "+91" + phone

    else:

        raise ValueError(
            "Invalid customer mobile number. "
            "Enter a valid 10-digit Indian number."
        )

    return phone


# ==========================================
# GENERATE SECURE INVOICE TOKEN
# ==========================================

def generate_invoice_token(
    bill_id,
    user_id
):

    token = secrets.token_urlsafe(32)

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=TOKEN_EXPIRY_MINUTES
    )

    tokens_collection.insert_one({

        "token": token,

        "bill_id": ObjectId(bill_id),

        "user_id": user_id,

        "created_at": now,

        "expires_at": expires_at

    })

    return token


# ==========================================
# GET PUBLIC INVOICE TOKEN
# ==========================================

def get_invoice_token(token):

    token_document = tokens_collection.find_one({

        "token": token,

        "expires_at": {
            "$gt": datetime.now(timezone.utc)
        }

    })

    return token_document


# ==========================================
# GENERATE PUBLIC PDF URL
# ==========================================

def generate_public_invoice_url(token):

    if not PUBLIC_BASE_URL:

        raise ValueError(
            "PUBLIC_BASE_URL is missing in environment variables."
        )

    base_url = PUBLIC_BASE_URL.rstrip("/")

    return (
        f"{base_url}/billing/public-invoice/{token}"
    )


# ==========================================
# SEND INVOICE THROUGH WHATSAPP
# ==========================================

def send_invoice_whatsapp(
    bill,
    bill_id,
    user_id
):

    customer_phone = normalize_customer_phone(
        bill.get("customer_phone")
    )

    if not PUBLIC_BASE_URL:
        raise ValueError(
            "PUBLIC_BASE_URL is missing."
        )

    if not TWILIO_CONTENT_SID:
        raise ValueError(
            "TWILIO_CONTENT_SID is not configured."
        )

    token = generate_invoice_token(
        bill_id=bill_id,
        user_id=user_id
    )

    pdf_url = generate_public_invoice_url(token)

    client = get_twilio_client()

    from_number = TWILIO_WHATSAPP_NUMBER.strip()

    if not from_number.startswith("whatsapp:"):
        from_number = f"whatsapp:{from_number}"

    to_number = f"whatsapp:{customer_phone}"

    now = datetime.now(timezone.utc)

    try:

        message = client.messages.create(
            from_=from_number,
            to=to_number,
            content_sid=TWILIO_CONTENT_SID,
            status_callback=(
                f"{PUBLIC_BASE_URL.rstrip('/')}"
                "/billing/whatsapp-status"
            )
        )

        delivery_collection.update_one(
            {
                "twilio_message_sid": message.sid
            },
            {
                "$set": {
                    "bill_id": ObjectId(bill_id),
                    "user_id": user_id,
                    "customer_phone": customer_phone,
                    "pdf_url": pdf_url,
                    "updated_at": now
                },
                "$setOnInsert": {
                    "twilio_message_sid": message.sid,
                    "status": message.status or "queued",
                    "created_at": now
                }
            },
            upsert=True
        )

        return {
            "success": True,
            "message": "Invoice submitted to Twilio successfully.",
            "message_sid": message.sid,
            "status": delivery_collection.find_one(
                {"twilio_message_sid": message.sid},
                {"status": 1}
            ).get("status"),
            "pdf_url": pdf_url
        }

    except Exception:

        logging.exception(
            "Twilio WhatsApp Invoice Sending Failed"
        )

        raise