from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.database import check_database_connection
from app.routes.auth import router as auth_router
from app.routes.products import router as products_router
from app.routes.sales import router as sales_router
from app.routes.billing import router as billing_router
from app.routes import reports
from app.routes import settings
from app.routes.whatsapp import router as whatsapp_router

app = FastAPI(
    title="WhatsApp AI Shopkeeper",
    description="AI-powered shop management system",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://whatsapp-ai-shopkeeper-frontend.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(products_router)
app.include_router(sales_router)
app.include_router(billing_router)
app.include_router(reports.router)
app.include_router(settings.router)
app.include_router(whatsapp_router)

@app.on_event("startup")
def startup_event():
    check_database_connection()


@app.get("/")
def home():
    return {
        "message": "WhatsApp AI Shopkeeper API Running Successfully!"
    }


@app.get("/health")
def health():
    return {
        "status": "Backend is running"
    }