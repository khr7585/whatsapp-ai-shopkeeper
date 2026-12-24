from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field, field_validator


class SaleCreate(BaseModel):
    product_id: str
    quantity: int = Field(gt=0, le=100000)
    payment_status: Literal["paid", "pending"] = "paid"

    @field_validator("product_id")
    @classmethod
    def validate_product_id(cls, value):
        if not ObjectId.is_valid(value):
            raise ValueError("Invalid product ID")

        return value


class SaleResponse(BaseModel):
    id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_amount: float
    payment_status: Literal["paid", "pending"]
    model_config = ConfigDict(from_attributes=True)