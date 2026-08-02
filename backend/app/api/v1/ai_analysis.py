
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.session import get_db
from app.models.ai_analysis import AiAnalysis
from app.schemas.ai_analysis import (
    MarketOverviewRequest,
    PortfolioDiagnosisRequest,
    StockRecommendationRequest,
    RiskWarningRequest,
    StockAnalysisRequest,
)
from app.services.ai import (
    MarketOverviewService,
    StockAnalysisService,
    PortfolioDiagnosisService,
    StockRecommendationService,
    RiskWarningService,
)

router = APIRouter(prefix="/api/v1/ai/analysis", tags=["ai-analysis"])


@router.post("/market-overview")
async def market_overview(
    request: MarketOverviewRequest,
    db: Session = Depends(get_db)
):
    service = MarketOverviewService(db=db)
    trade_date = request.trade_date.strftime("%Y-%m-%d") if request.trade_date else None
    result = service.generate(trade_date=trade_date, model_id=request.model_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "分析失败"))
    return result["content"]


@router.get("/market-overview")
async def get_market_overview(
    analysis_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    query = db.query(AiAnalysis).filter(AiAnalysis.analysis_type == "market_overview")
    if analysis_date:
        try:
            target_date = date.fromisoformat(analysis_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="date 格式应为 YYYY-MM-DD")
        query = query.filter(AiAnalysis.analysis_date == target_date)
    record = query.order_by(desc(AiAnalysis.analysis_date)).first()
    if not record:
        raise HTTPException(status_code=404, detail="未找到市场总览分析")
    return record.content


@router.post("/stock/{ts_code}")
async def stock_analysis(
    ts_code: str,
    request: StockAnalysisRequest,
    db: Session = Depends(get_db)
):
    service = StockAnalysisService(db=db)
    result = service.analyze(ts_code, model_id=request.model_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "分析失败"))
    return result["content"]


@router.get("/stock/{ts_code}")
async def get_stock_analysis(
    ts_code: str,
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db)
):
    records = (
        db.query(AiAnalysis)
        .filter(AiAnalysis.analysis_type == "stock_analysis", AiAnalysis.target == ts_code)
        .order_by(desc(AiAnalysis.analysis_date))
        .limit(days)
        .all()
    )
    return {"ts_code": ts_code, "data": [{"date": r.analysis_date.isoformat(), "content": r.content} for r in records]}


@router.post("/portfolio-diagnosis")
async def portfolio_diagnosis(
    request: PortfolioDiagnosisRequest,
    db: Session = Depends(get_db)
):
    service = PortfolioDiagnosisService(db=db)
    result = service.diagnose(request.positions, model_id=request.model_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "诊断失败"))
    return result["content"]


@router.post("/recommend")
async def stock_recommendation(
    request: StockRecommendationRequest,
    db: Session = Depends(get_db)
):
    service = StockRecommendationService(db=db)
    result = service.recommend(top_n=request.top_n, model_id=request.model_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "推荐失败"))
    return result["content"]


@router.get("/recommend")
async def get_stock_recommendation(
    analysis_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    query = db.query(AiAnalysis).filter(AiAnalysis.analysis_type == "stock_recommendation")
    if analysis_date:
        try:
            target_date = date.fromisoformat(analysis_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="date 格式应为 YYYY-MM-DD")
        query = query.filter(AiAnalysis.analysis_date == target_date)
    record = query.order_by(desc(AiAnalysis.analysis_date)).first()
    if not record:
        raise HTTPException(status_code=404, detail="未找到选股推荐")
    return record.content


@router.post("/risk-warning")
async def risk_warning(
    request: RiskWarningRequest,
    db: Session = Depends(get_db)
):
    service = RiskWarningService(db=db)
    result = service.analyze(model_id=request.model_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "预警失败"))
    return result["content"]


@router.get("/risk-warning")
async def get_risk_warning(
    analysis_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    query = db.query(AiAnalysis).filter(AiAnalysis.analysis_type == "risk_warning")
    if analysis_date:
        try:
            target_date = date.fromisoformat(analysis_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="date 格式应为 YYYY-MM-DD")
        query = query.filter(AiAnalysis.analysis_date == target_date)
    record = query.order_by(desc(AiAnalysis.analysis_date)).first()
    if not record:
        raise HTTPException(status_code=404, detail="未找到风险预警")
    return record.content
