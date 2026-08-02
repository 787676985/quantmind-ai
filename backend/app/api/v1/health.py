
from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME
    }

