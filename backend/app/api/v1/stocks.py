
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.services.stock_service import get_stock_list, get_stock_by_ts_code

router = APIRouter(prefix="/api/v1/stocks", tags=["stocks"])


@router.get("")
async def list_stocks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    industry: Optional[str] = None,
    db: Session = Depends(get_db)
):
    result = get_stock_list(db, page=page, page_size=page_size, keyword=keyword, industry=industry)
    return result["data"]


@router.get("/{ts_code}")
async def get_stock(ts_code: str, db: Session = Depends(get_db)):
    stock = get_stock_by_ts_code(db, ts_code)
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    return stock
