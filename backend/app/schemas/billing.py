
from pydantic import BaseModel, Field


class BillItem(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class BillCreate(BaseModel):
    customer_name: str | None = None
    customer_phone: str | None = None

    items: list[BillItem] = Field(min_length=1)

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

    customer_name: str | None = None
    customer_phone: str | None = None

    items: list[BillItemResponse]

    subtotal: float
    discount: float
    total_amount: float

    created_at: str