from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2)
    email: EmailStr | None = None
    shop_name: str | None = None
    phone: str | None = None
    address: str | None = None


class NotificationPreferences(BaseModel):
    sales_alerts: bool = True
    low_stock_alerts: bool = True
    payment_alerts: bool = True


class PreferencesUpdate(BaseModel):
    language: Literal["English", "Telugu", "Hindi"] | None = None

    notifications: NotificationPreferences | None = None


class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)