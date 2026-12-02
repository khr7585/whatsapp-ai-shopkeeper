from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2)
    email: Optional[EmailStr] = None
    shop_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class NotificationPreferences(BaseModel):
    sales_alerts: bool = True
    low_stock_alerts: bool = True
    payment_alerts: bool = True


class PreferencesUpdate(BaseModel):
    language: Optional[
        Literal["English", "Telugu", "Hindi"]
    ] = None

    notifications: Optional[NotificationPreferences] = None


class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)