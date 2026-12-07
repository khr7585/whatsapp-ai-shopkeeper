from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from datetime import datetime, timezone
from pymongo import ReturnDocument
from app.services.billing_service import (
    generate_bill,
    format_bill
)
from app.config.database import db, client
from app.schemas.billing import BillCreate
from app.utils.dependencies import get_current_user


router = APIRouter(
    prefix="/billing",
    tags=["Billing"]
)

bills_collection = db["bills"]
sales_collection = db["sales"]
products_collection = db["products"]


def format_bill(bill):
    return {
        "id": str(bill["_id"]),
        "bill_number": bill["bill_number"],
        "customer_name": bill.get("customer_name"),
        "customer_phone": bill.get("customer_phone"),
        "items": bill["items"],
        "subtotal": bill["subtotal"],
        "discount": bill["discount"],
        "total_amount": bill["total_amount"],
        "created_at": bill["created_at"].isoformat()
    }


@router.post("/")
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

    return [format_bill(bill) for bill in bills]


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