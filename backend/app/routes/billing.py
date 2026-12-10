import os
import logging
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse, Response
from bson import ObjectId
from twilio.request_validator import RequestValidator

from app.services.billing_service import (
    generate_bill,
    format_bill
)

from app.services.invoice_pdf_service import (
    generate_invoice_pdf
)

from app.services.invoice_delivery_service import (
    send_invoice_whatsapp,
    get_invoice_token
)

from app.config.database import db
from app.schemas.billing import BillCreate
from app.utils.dependencies import get_current_user


router = APIRouter(
    prefix="/billing",
    tags=["Billing"]
)


bills_collection = db["bills"]
delivery_collection = db["invoice_deliveries"]


# ==========================================
# CREATE BILL
# ==========================================

@router.post("/")
def create_bill(
    bill: BillCreate,
    current_user: dict = Depends(get_current_user)
):
    return generate_bill(
        user_id=current_user["_id"],
        bill=bill
    )


# ==========================================
# GET ALL BILLS
# ==========================================

@router.get("/")
def get_bills(
    current_user: dict = Depends(get_current_user)
):

    bills = bills_collection.find(
        {"user_id": current_user["_id"]}
    ).sort("created_at", -1)

    return [
        format_bill(bill)
        for bill in bills
    ]


# ==========================================
# GET SINGLE BILL
# ==========================================

@router.get("/{bill_id}")
def get_bill(
    bill_id: str,
    current_user: dict = Depends(get_current_user)
):

    if not ObjectId.is_valid(bill_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid bill ID"
        )

    bill = bills_collection.find_one({
        "_id": ObjectId(bill_id),
        "user_id": current_user["_id"]
    })

    if not bill:
        raise HTTPException(
            status_code=404,
            detail="Bill not found"
        )

    return format_bill(bill)


# ==========================================
# DOWNLOAD PDF INVOICE
# ==========================================

@router.get("/{bill_id}/pdf")
def download_invoice(
    bill_id: str,
    current_user: dict = Depends(get_current_user)
):

    if not ObjectId.is_valid(bill_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid bill ID"
        )

    bill = bills_collection.find_one({
        "_id": ObjectId(bill_id),
        "user_id": current_user["_id"]
    })

    if not bill:
        raise HTTPException(
            status_code=404,
            detail="Bill not found"
        )

    pdf_buffer = generate_invoice_pdf(bill)

    filename = f"{bill['bill_number']}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        }
    )


# ==========================================
# SEND INVOICE THROUGH WHATSAPP
# ==========================================

@router.post("/{bill_id}/send-whatsapp")
def send_invoice(
    bill_id: str,
    current_user: dict = Depends(get_current_user)
):

    if not ObjectId.is_valid(bill_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid bill ID"
        )

    # Verify that this bill belongs to the logged-in user.
    bill = bills_collection.find_one({
        "_id": ObjectId(bill_id),
        "user_id": current_user["_id"]
    })

    if not bill:
        raise HTTPException(
            status_code=404,
            detail="Bill not found"
        )

    try:
        result = send_invoice_whatsapp(
            bill=bill,
            bill_id=bill_id,
            user_id=current_user["_id"]
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        logging.exception("WhatsApp Invoice Delivery Error")

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# PUBLIC SECURE INVOICE PDF
# ==========================================

@router.get("/public-invoice/{token}")
def get_public_invoice(token: str):

    # Verify temporary token.
    token_document = get_invoice_token(token)

    if not token_document:
        raise HTTPException(
            status_code=404,
            detail="Invoice link is invalid or expired."
        )

    # Verify invoice belongs to the token owner.
    bill = bills_collection.find_one({
        "_id": token_document["bill_id"],
        "user_id": token_document["user_id"]
    })

    if not bill:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found."
        )

    pdf_buffer = generate_invoice_pdf(bill)

    filename = f"{bill['bill_number']}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'inline; filename="{filename}"'
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff"
        }
    )


# ==========================================
# TWILIO WHATSAPP DELIVERY STATUS CALLBACK
# ==========================================

@router.post("/whatsapp-status")
async def whatsapp_status(request: Request):

    form_data = await request.form()

    # Validate Twilio webhook signature.
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")

    if not auth_token:
        raise HTTPException(
            status_code=500,
            detail="Twilio authentication is not configured."
        )

    validator = RequestValidator(auth_token)

    signature = request.headers.get(
        "X-Twilio-Signature",
        ""
    )

    is_valid = validator.validate(
        str(request.url),
        dict(form_data),
        signature
    )

    if not is_valid:
        raise HTTPException(
            status_code=403,
            detail="Invalid Twilio signature."
        )

    message_sid = form_data.get("MessageSid")
    message_status = form_data.get("MessageStatus")
    error_code = form_data.get("ErrorCode")
    error_message = form_data.get("ErrorMessage")

    if not message_sid:
        return Response(status_code=204)

    delivery_collection.update_one(
        {"twilio_message_sid": message_sid},
        {
            "$set": {
                "status": message_status,
                "error_code": error_code,
                "error_message": error_message
            }
        }
    )

    return Response(status_code=204)