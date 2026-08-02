
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.services.money_flow_service import get_money_flows

router = APIRouter(prefix="/api/v1/money_flow", tags=["money_flow"])


@router.get("/{ts_code}")
async def list_money_flow(
    ts_code: str,
    days: int = Query(5, ge=1, le=60),
    db: Session = Depends(get_db)
):
    data = get_money_flows(db, ts_code, days)
    return {"ts_code": ts_code, "items": data}
