
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.services.fundamental_service import get_fundamentals

router = APIRouter(prefix="/api/v1/fundamentals", tags=["fundamentals"])


@router.get("/{ts_code}")
async def list_fundamentals(
    ts_code: str,
    days: int = Query(5, ge=1, le=60),
    db: Session = Depends(get_db)
):
    data = get_fundamentals(db, ts_code, days)
    return {"ts_code": ts_code, "items": data}
