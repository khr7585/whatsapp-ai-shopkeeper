from pydantic import BaseModel, Field
from typing import Optional


class ProductCreate(BaseModel):

    product_name: str = Field(min_length=2)

    category: str

    price: float = Field(gt=0)

    stock: int = Field(ge=0)

    low_stock_limit: int = Field(ge=0)


class ProductUpdate(BaseModel):

    product_name: Optional[str] = None

    category: Optional[str] = None

    price: Optional[float] = Field(default=None, gt=0)

    stock: Optional[int] = Field(default=None, ge=0)

    low_stock_limit: Optional[int] = Field(default=None, ge=0)


class ProductResponse(BaseModel):

    id: str

    product_name: str

    category: str

    price: float

    stock: int

    low_stock_limit: int