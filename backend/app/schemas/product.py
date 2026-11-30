from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional


class ProductCreate(BaseModel):
    product_name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    low_stock_limit: int = Field(ge=0)

    @field_validator("product_name", "category")
    @classmethod
    def clean_text(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Must contain at least 2 characters")

        return value


class ProductUpdate(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    category: Optional[str] = Field(default=None, min_length=2, max_length=50)
    price: Optional[float] = Field(default=None, gt=0)
    stock: Optional[int] = Field(default=None, ge=0)
    low_stock_limit: Optional[int] = Field(default=None, ge=0)

    @field_validator("product_name", "category")
    @classmethod
    def clean_optional_text(cls, value):
        if value is not None:
            value = value.strip()

            if len(value) < 2:
                raise ValueError("Must contain at least 2 characters")

        return value


class ProductResponse(BaseModel):
    id: str
    product_name: str
    category: str
    price: float
    stock: int
    low_stock_limit: int

    model_config = ConfigDict(from_attributes=True)