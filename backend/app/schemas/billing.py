from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from bson import ObjectId


class BillItem(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class BillCreate(BaseModel):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None

    items: List[BillItem] = Field(min_length=1)

    discount: float = Field(default=0, ge=0)


class BillItemResponse(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_price: float


class BillResponse(BaseModel):
    id: str
    bill_number: str

    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None

    items: List[BillItemResponse]

    subtotal: float
    discount: float
    total_amount: float

    created_at: str