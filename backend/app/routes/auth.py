from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError
from app.config.database import db
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserLogin,
    TokenResponse
)
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.utils.dependencies import get_current_user
from fastapi import Depends


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

users_collection = db["users"]


# 1. USER REGISTRATION
@router.post("/register", response_model=UserResponse)
def register_user(user: UserCreate):

    # Check whether email already exists
    existing_user = users_collection.find_one(
        {"email": user.email}
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Hash password
    hashed_password = hash_password(user.password)

    # Create user document
    user_data = {
        "name": user.name,
        "email": user.email,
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


# 2. USER LOGIN
@router.post("/login", response_model=TokenResponse)
def login_user(user: UserLogin):

    # Find user by email
    existing_user = users_collection.find_one(
        {"email": user.email}
    )

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Verify password
    if not verify_password(
        user.password,
        existing_user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Generate JWT access token
    access_token = create_access_token(
        data={
            "sub": str(existing_user["_id"])
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
@router.get("/me")
def get_user_profile(
    current_user: dict = Depends(get_current_user)
):

    return {
        "id": str(current_user["_id"]),
        "name": current_user["name"],
        "email": current_user["email"]
    }