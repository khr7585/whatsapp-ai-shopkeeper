import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL")

if not MONGODB_URL:
    raise ValueError("MONGODB_URL is missing in .env file")

client = MongoClient(
    MONGODB_URL,
    serverSelectionTimeoutMS=5000
)

db = client["shopkeeper_db"]
db["users"].create_index("email", unique=True)

def check_database_connection():
    try:
        client.admin.command("ping")
        print("MongoDB Connected Successfully!")
    except Exception as e:
        print("MongoDB Connection Failed:", e)
        raise