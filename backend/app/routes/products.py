from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.config.database import db
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.utils.dependencies import get_current_user

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

products_collection = db["products"]

CurrentUser = Annotated[dict, Depends(get_current_user)]


# ADD PRODUCT
@router.post("/", response_model=ProductResponse)
def add_product(
    product: ProductCreate,
    current_user: CurrentUser
):

    product_data = product.model_dump()

    product_data["user_id"] = current_user["_id"]
    product_data["created_at"] = datetime.now(UTC)

    result = products_collection.insert_one(product_data)

    return {
        "id": str(result.inserted_id),
        **product.model_dump()
    }


# GET ALL PRODUCTS
@router.get("/")
def get_products(
    current_user: CurrentUser
):

    products = products_collection.find(
        {"user_id": current_user["_id"]}
    )

    result = []

    for product in products:
        result.append({
            "id": str(product["_id"]),
            "product_name": product["product_name"],
            "category": product["category"],
            "price": product["price"],
            "stock": product["stock"],
            "low_stock_limit": product["low_stock_limit"]
        })

    return result


# GET LOW STOCK PRODUCTS
@router.get("/low-stock")
def get_low_stock_products(
    current_user: CurrentUser
):

    products = products_collection.find({
        "user_id": current_user["_id"],
        "$expr": {
            "$lte": ["$stock", "$low_stock_limit"]
        }
    })

    result = []

    for product in products:
        result.append({
            "id": str(product["_id"]),
            "product_name": product["product_name"],
            "category": product["category"],
            "price": product["price"],
            "stock": product["stock"],
            "low_stock_limit": product["low_stock_limit"]
        })

    return result


# GET SINGLE PRODUCT
@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: str,
    current_user: CurrentUser
):

    if not ObjectId.is_valid(product_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid product ID"
        )

    product = products_collection.find_one({
        "_id": ObjectId(product_id),
        "user_id": current_user["_id"]
    })

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "id": str(product["_id"]),
        "product_name": product["product_name"],
        "category": product["category"],
        "price": product["price"],
        "stock": product["stock"],
        "low_stock_limit": product["low_stock_limit"]
    }


# UPDATE PRODUCT
# UPDATE PRODUCT
@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: str,
    product: ProductUpdate,
    current_user: CurrentUser
):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid product ID"
        )

    update_data = product.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    result = products_collection.update_one(
        {
            "_id": ObjectId(product_id),
            "user_id": current_user["_id"]
        },
        {
            "$set": update_data
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    updated_product = products_collection.find_one({
        "_id": ObjectId(product_id),
        "user_id": current_user["_id"]
    })

    if not updated_product:
        raise HTTPException(
            status_code=404,
            detail="Updated product not found"
        )

    return {
        "id": str(updated_product["_id"]),
        "product_name": updated_product["product_name"],
        "category": updated_product["category"],
        "price": updated_product["price"],
        "stock": updated_product["stock"],
        "low_stock_limit": updated_product["low_stock_limit"]
    }

# DELETE PRODUCT
@router.delete("/{product_id}")
def delete_product(
    product_id: str,
    current_user: CurrentUser
):

    if not ObjectId.is_valid(product_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid product ID"
        )

    result = products_collection.delete_one({
        "_id": ObjectId(product_id),
        "user_id": current_user["_id"]
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "message": "Product deleted successfully"
    }