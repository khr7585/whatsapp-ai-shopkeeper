from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from bson import ObjectId

from app.services.billing_service import (
    generate_bill,
    format_bill
)

from app.services.invoice_pdf_service import (
    generate_invoice_pdf
)

from app.config.database import db
from app.schemas.billing import BillCreate
from app.utils.dependencies import get_current_user


router = APIRouter(
    prefix="/billing",
    tags=["Billing"]
)


bills_collection = db["bills"]


@router.post("/")
def create_bill(
    bill: BillCreate,
    current_user: dict = Depends(get_current_user)
):

    return generate_bill(
        user_id=current_user["_id"],
        bill=bill
    )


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