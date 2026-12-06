from app.config.database import db
from bson import ObjectId

products_collection = db["products"]

USER_ID = ObjectId("6b092bf4001847ea0a198778")

products = products_collection.find({
    "user_id": USER_ID
})

print("\n========== YOUR MONGODB PRODUCTS ==========\n")

for product in products:

    print("Product Name:", product["product_name"])
    print("Product ID:", product["_id"])
    print("Price:", product["price"])
    print("Stock:", product["stock"])
    print("------------------------------------------")

print("\n==========================================")