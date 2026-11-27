from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId

from app.config.database import db
from app.utils.security import verify_access_token


security = HTTPBearer()

users_collection = db["users"]


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    # Verify JWT token
    payload = verify_access_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Get user ID from token
    user_id = payload.get("sub")

    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=401,
            detail="Invalid user token"
        )

    # Find user in MongoDB
    current_user = users_collection.find_one(
        {"_id": ObjectId(user_id)}
    )

    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return current_user