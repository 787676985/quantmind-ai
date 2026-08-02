
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.session import get_db
from app.models.strategy_score import StrategyScore
from app.schemas.strategy import BatchScoreRequest, TotalScore
from app.services.strategy import create_strategy_manager
from app.core.logger import app_logger

router = APIRouter(prefix="/api/v1/strategy", tags=["strategy"])


def _total_score_to_response(score: TotalScore, trade_date: Optional[date] = None) -> Dict[str, Any]:
    data = score.model_dump()
    data["trade_date"] = trade_date.isoformat() if trade_date else datetime.now().strftime("%Y-%m-%d")
    data["strategy_details"] = [
        {
            "strategy_name": d.strategy_name,
            "score": d.score,
            "signal": d.signal,
            "detail": d.detail,
        }
        for d in score.strategy_details
    ]
    return data


def _save_score(db: Session, score: TotalScore, trade_date: date) -> StrategyScore:
    record = StrategyScore(
        ts_code=score.ts_code,
        trade_date=trade_date,
        total_score=score.total_score,
        grade=score.grade,
        signal=score.signal,
        group_scores=score.group_scores,
        strategy_details=[d.model_dump() for d in score.strategy_details],
        recommend=score.recommend,
        risk=score.risk,
    )
    db.merge(record)
    db.commit()
    return record


@router.post("/score/{ts_code}")
async def score_single_stock(
    ts_code: str,
    save_result: bool = Query(True),
    trade_date: Optional[str] = Query(None, description="YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db)
):
    manager = create_strategy_manager(db=db)
    try:
        total = manager.run_all(ts_code)
    except Exception as e:
        app_logger.error(f"Failed to score {ts_code}: {e}")
        raise HTTPException(status_code=500, detail="策略计算失败，请检查日志")

    target_date = date.today()
    if trade_date:
        try:
            target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="trade_date 格式应为 YYYY-MM-DD")

    if save_result:
        _save_score(db, total, target_date)

    return _total_score_to_response(total, target_date)


@router.post("/score/batch")
async def score_batch_stocks(
    request: BatchScoreRequest,
    trade_date: Optional[str] = Query(None, description="YYYY-MM-DD，默认今天"),
    db: Session = Depends(get_db)
):
    target_date = date.today()
    if trade_date:
        try:
            target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="trade_date 格式应为 YYYY-MM-DD")

    manager = create_strategy_manager(db=db)
    results: List[Dict[str, Any]] = []

    for ts_code in request.ts_codes:
        try:
            total = manager.run_all(ts_code)
            if request.save_result:
                _save_score(db, total, target_date)
            results.append({
                "ts_code": ts_code,
                "success": True,
                "data": _total_score_to_response(total, target_date)
            })
        except Exception as e:
            app_logger.error(f"Batch score failed for {ts_code}: {e}")
            results.append({"ts_code": ts_code, "success": False, "error": str(e)})

    return {
        "total": len(request.ts_codes),
        "success_count": sum(1 for r in results if r["success"]),
        "fail_count": sum(1 for r in results if not r["success"]),
        "results": results
    }


@router.get("/scores")
async def list_scores(
    date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    min_score: Optional[float] = Query(None, ge=0, le=100),
    grade: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(StrategyScore)

    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="date 格式应为 YYYY-MM-DD")
        query = query.filter(StrategyScore.trade_date == target_date)

    if min_score is not None:
        query = query.filter(StrategyScore.total_score >= min_score)

    if grade:
        query = query.filter(StrategyScore.grade == grade.upper())

    total = query.count()
    records = (
        query.order_by(desc(StrategyScore.total_score))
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
                "ts_code": r.ts_code,
                "trade_date": r.trade_date.isoformat(),
                "total_score": r.total_score,
                "grade": r.grade,
                "signal": r.signal,
                "group_scores": r.group_scores,
                "recommend": r.recommend,
                "risk": r.risk,
            }
            for r in records
        ]
    }


@router.get("/scores/{ts_code}")
async def get_stock_scores(
    ts_code: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    records = (
        db.query(StrategyScore)
        .filter(StrategyScore.ts_code == ts_code)
        .order_by(desc(StrategyScore.trade_date))
        .limit(days)
        .all()
    )
    return {
        "ts_code": ts_code,
        "days": days,
        "data": [
            {
                "trade_date": r.trade_date.isoformat(),
                "total_score": r.total_score,
                "grade": r.grade,
                "signal": r.signal,
                "group_scores": r.group_scores,
                "recommend": r.recommend,
                "risk": r.risk,
            }
            for r in records
        ]
    }


@router.get("/list")
async def list_strategies(db: Session = Depends(get_db)):
    manager = create_strategy_manager(db=db)
    return {"strategies": manager.get_all_strategies()}
