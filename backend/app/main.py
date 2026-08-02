
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import init_db
from app.database.redis import get_redis_client, close_redis_client
from app.api.v1 import api_v1_router
from app.services.ai.seed import seed_ai_channels


@asynccontextmanager
async def lifespan(app: FastAPI):
    app_logger.info(f"Starting {settings.APP_NAME}...")

    try:
        init_db()
        seed_ai_channels()
        get_redis_client()
    except Exception as e:
        app_logger.error(f"Failed to initialize services: {e}")
        raise

    yield
    
    try:
        close_redis_client()
        app_logger.info(f"{settings.APP_NAME} stopped successfully")
    except Exception as e:
        app_logger.error(f"Error during shutdown: {e}")


app = FastAPI(
    title=settings.APP_NAME,
    docs_url=None if settings.APP_ENV == "production" else "/docs",
    redoc_url=None if settings.APP_ENV == "production" else "/redoc",
    openapi_url=None if settings.APP_ENV == "production" else "/openapi.json",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL] if settings.FRONTEND_URL else ["http://localhost:8088"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(api_v1_router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to QuantMind AI",
        "service": settings.APP_NAME,
    }
