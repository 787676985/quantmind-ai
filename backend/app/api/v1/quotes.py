
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.services.quote_service import get_daily_quotes

router = APIRouter(prefix="/api/v1/quotes", tags=["quotes"])


@router.get("/{ts_code}/daily")
async def list_daily_quotes(
    ts_code: str,
    start_date: str = Query(..., min_length=8, max_length=8),
    end_date: str = Query(..., min_length=8, max_length=8),
    db: Session = Depends(get_db)
):
    try:
        int(start_date)
        int(end_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="start_date and end_date must be YYYYMMDD")

    data = get_daily_quotes(db, ts_code, start_date, end_date)
    return {"ts_code": ts_code, "items": data}
