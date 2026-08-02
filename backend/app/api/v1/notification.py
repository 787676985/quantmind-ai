
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.session import get_db
from app.models.notification import Notification
from app.schemas.notification import (
    NotificationTriggerRequest,
    NotificationSendRequest,
    NotificationStatusResponse,
)
from app.services.notification.notification_service import NotificationService
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/api/v1/notification", tags=["notification"])


def _service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(db=db)


@router.post("/trigger/market-overview")
async def trigger_market_overview(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_market_overview(date_str=request.date)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail="发送失败")
    return result


@router.post("/trigger/stock-recommendation")
async def trigger_stock_recommendation(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_stock_recommendation(date_str=request.date)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "发送失败"))
    return result


@router.post("/trigger/risk-warning")
async def trigger_risk_warning(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_risk_warning(date_str=request.date)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "发送失败"))
    return result


@router.post("/trigger/daily-summary")
async def trigger_daily_summary(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_daily_summary(date_str=request.date)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "发送失败"))
    return result


@router.post("/trigger/strategy-report")
async def trigger_strategy_report(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_strategy_report(date_str=request.date)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "发送失败"))
    return result


@router.post("/trigger/all")
async def trigger_all(
    request: NotificationTriggerRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    return service.send_all(date_str=request.date)


@router.post("/send")
async def send_manual(
    request: NotificationSendRequest,
    service: NotificationService = Depends(_service),
    user=Depends(get_current_user),
):
    result = service.send_manual(title=request.title, content=request.content)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "发送失败"))
    return result


@router.get("/history")
async def get_history(
    type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Notification)
    if type:
        query = query.filter(Notification.type == type)
    if status:
        query = query.filter(Notification.status == status)

    total = query.count()
    records = (
        query.order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": [
            {
                "id": r.id,
                "type": r.type,
                "title": r.title,
                "content": r.content,
                "status": r.status,
                "error_msg": r.error_msg,
                "webhook_configured": bool(r.webhook_url),
                "sent_at": r.sent_at.isoformat() if r.sent_at else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ],
    }


@router.get("/status")
async def get_status():
    webhook_url = getattr(settings, "FEISHU_WEBHOOK_URL", None) or getattr(settings, "FEISHU_WEBHOOK", None)
    enabled = getattr(settings, "FEISHU_ENABLED", True)
    return NotificationStatusResponse(
        enabled=enabled,
        webhook_configured=bool(webhook_url),
    )
