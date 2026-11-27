from pydantic import BaseModel, Field
from typing import Literal


class SaleCreate(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)
    payment_status: Literal["paid", "pending"] = "paid"


class SaleResponse(BaseModel):
    id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_amount: float
    payment_status: str