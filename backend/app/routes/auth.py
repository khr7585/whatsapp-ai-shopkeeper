from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pymongo.errors import DuplicateKeyError

from app.config.database import db
from app.schemas.user import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
    WhatsAppNumberUpdate,
)
from app.utils.dependencies import get_current_user
from app.utils.security import (
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

users_collection = db["users"]


# USER REGISTRATION
@router.post("/register", response_model=UserResponse)
def register_user(user: UserCreate):

    existing_user = users_collection.find_one(
        {"email": user.email.strip().lower()}
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = hash_password(user.password)

    user_data = {
        "name": user.name,
        "email": user.email.strip().lower(),
        "password": hashed_password
    }

    try:
        result = users_collection.insert_one(user_data)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    return {
        "id": str(result.inserted_id),
        "name": user.name,
        "email": user.email
    }


# USER LOGIN
@router.post("/login", response_model=TokenResponse)
def login_user(user: UserLogin):

    existing_user = users_collection.find_one(
        {"email": user.email}
    )

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        user.password,
        existing_user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={
            "sub": str(existing_user["_id"])
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# GET USER PROFILE
@router.get("/me")
def get_user_profile(
    current_user: Annotated[dict, Depends(get_current_user)]
):

    return {
        "id": str(current_user["_id"]),
        "name": current_user["name"],
        "email": current_user["email"],
        "phone_number": current_user.get("phone_number")
    }


# LINK WHATSAPP NUMBER
@router.post("/link-whatsapp")
def link_whatsapp_number(
    data: WhatsAppNumberUpdate,
    current_user: Annotated[dict, Depends(get_current_user)]
):

    existing_user = users_collection.find_one({
        "phone_number": data.phone_number,
        "_id": {"$ne": current_user["_id"]}
    })

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="This WhatsApp number is already linked to another account"
        )

    users_collection.update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "phone_number": data.phone_number
            }
        }
    )

    return {
        "message": "WhatsApp number linked successfully",
        "phone_number": data.phone_number
    }