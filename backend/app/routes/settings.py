from fastapi import APIRouter, Depends, HTTPException

from app.config.database import db
from app.schemas.settings import PasswordUpdate, PreferencesUpdate, ProfileUpdate
from app.utils.dependencies import get_current_user
from app.utils.security import hash_password, verify_password

router = APIRouter(
    prefix="/settings",
    tags=["Settings"]
)

users_collection = db["users"]


# GET SETTINGS
@router.get("/")
def get_settings(
    current_user=Depends(get_current_user)
):
    return {
        "id": str(current_user["_id"]),
        "name": current_user.get("name", ""),
        "email": current_user.get("email", ""),
        "shop_name": current_user.get("shop_name", ""),
        "phone": current_user.get("phone", ""),
        "address": current_user.get("address", ""),
        "language": current_user.get("language", "English"),
        "notifications": current_user.get(
            "notifications",
            {
                "sales_alerts": True,
                "low_stock_alerts": True,
                "payment_alerts": True
            }
        )
    }


# UPDATE PROFILE
@router.put("/profile")
def update_profile(
    profile: ProfileUpdate,
    current_user=Depends(get_current_user)
):
    update_data = profile.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    if "email" in update_data:
        update_data["email"] = update_data["email"].strip().lower()

        existing_user = users_collection.find_one({
            "email": update_data["email"],
            "_id": {"$ne": current_user["_id"]}
        })

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

    users_collection.update_one(
        {"_id": current_user["_id"]},
        {"$set": update_data}
    )

    updated_user = users_collection.find_one({
    "_id": current_user["_id"]
})
    if not updated_user:
        raise HTTPException(
        status_code=404,
        detail="User not found"
    )

    return {
        "message": "Profile updated successfully",
        "name": updated_user.get("name", ""),
        "email": updated_user.get("email", ""),
        "shop_name": updated_user.get("shop_name", ""),
        "phone": updated_user.get("phone", ""),
        "address": updated_user.get("address", "")
    }


# UPDATE PREFERENCES
@router.put("/preferences")
def update_preferences(
    preferences: PreferencesUpdate,
    current_user=Depends(get_current_user)
):
    update_data = preferences.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No preferences provided"
        )

    users_collection.update_one(
        {"_id": current_user["_id"]},
        {"$set": update_data}
    )

    return {
        "message": "Preferences updated successfully",
        **update_data
    }


# CHANGE PASSWORD
@router.put("/change-password")
def change_password(
    password_data: PasswordUpdate,
    current_user=Depends(get_current_user)
):
    if not verify_password(
        password_data.current_password,
        current_user["password"]
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if password_data.current_password == password_data.new_password:
        raise HTTPException(
            status_code=400,
            detail="New password must be different"
        )

    new_hashed_password = hash_password(
        password_data.new_password
    )

    users_collection.update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "password": new_hashed_password
            }
        }
    )

    return {
        "message": "Password changed successfully"
    }