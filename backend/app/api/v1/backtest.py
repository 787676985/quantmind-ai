
from datetime import datetime
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.session import get_db
from app.models.backtest_result import BacktestResult as BacktestResultModel
from app.schemas.backtest import BacktestRequest, BacktestResult
from app.services.backtest.engine import BacktestEngine
from app.services.strategy import create_strategy_manager
from app.core.logger import app_logger

router = APIRouter(prefix="/api/v1/backtest", tags=["backtest"])


def _strategy_by_name(manager, name: str):
    for strategy in manager.strategies.values():
        if strategy.name == name:
            return strategy
    return None


@router.post("/run")
async def run_backtest(
    request: BacktestRequest,
    save_result: bool = Query(True),
    db: Session = Depends(get_db)
):
    manager = create_strategy_manager(db=db)
    strategy = _strategy_by_name(manager, request.strategy_name)
    if not strategy:
        raise HTTPException(
            status_code=400,
            detail=f"策略不存在: {request.strategy_name}"
        )

    engine = BacktestEngine(db=db)
    try:
        result = engine.run(
            strategy=strategy,
            ts_codes=request.ts_codes,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            commission_rate=request.commission_rate,
        )
    except Exception as e:
        app_logger.error(f"Backtest failed: {e}")
        raise HTTPException(status_code=500, detail="回测执行失败，请检查日志")

    if save_result:
        record = BacktestResultModel(
            strategy_name=result.strategy_name,
            start_date=datetime.strptime(result.start_date, "%Y%m%d").date(),
            end_date=datetime.strptime(result.end_date, "%Y%m%d").date(),
            initial_capital=result.initial_capital,
            final_capital=result.final_capital,
            total_return=result.total_return,
            annual_return=result.annual_return,
            max_drawdown=result.max_drawdown,
            win_rate=result.win_rate,
            total_trades=result.total_trades,
            profit_trades=result.profit_trades,
            loss_trades=result.loss_trades,
            daily_returns=[dict(d) for d in result.daily_returns],
            trade_records=[t.model_dump() for t in result.trade_records],
        )
        db.add(record)
        db.commit()
        db.refresh(record)

    return result.model_dump()


@router.get("/results")
async def list_backtest_results(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(BacktestResultModel)
    total = query.count()
    records = (
        query.order_by(desc(BacktestResultModel.created_at))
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
                "strategy_name": r.strategy_name,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "initial_capital": r.initial_capital,
                "final_capital": r.final_capital,
                "total_return": r.total_return,
                "annual_return": r.annual_return,
                "max_drawdown": r.max_drawdown,
                "win_rate": r.win_rate,
                "total_trades": r.total_trades,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ]
    }


@router.get("/results/{result_id}")
async def get_backtest_result(result_id: int, db: Session = Depends(get_db)):
    record = db.query(BacktestResultModel).filter(BacktestResultModel.id == result_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="回测结果不存在")

    return {
        "id": record.id,
        "strategy_name": record.strategy_name,
        "start_date": record.start_date.isoformat(),
        "end_date": record.end_date.isoformat(),
        "initial_capital": record.initial_capital,
        "final_capital": record.final_capital,
        "total_return": record.total_return,
        "annual_return": record.annual_return,
        "max_drawdown": record.max_drawdown,
        "win_rate": record.win_rate,
        "total_trades": record.total_trades,
        "profit_trades": record.profit_trades,
        "loss_trades": record.loss_trades,
        "daily_returns": record.daily_returns,
        "trade_records": record.trade_records,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }
