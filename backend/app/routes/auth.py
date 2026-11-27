from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError

from app.config.database import db
from app.schemas.user import UserCreate, UserResponse
from app.utils.security import hash_password

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

users_collection = db["users"]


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