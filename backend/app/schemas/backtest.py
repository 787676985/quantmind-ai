
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TradeRecord(BaseModel):
    trade_date: str
    ts_code: str
    action: str  # buy / sell
    price: float
    volume: int
    amount: float
    commission: float
    reason: str = ""


class BacktestRequest(BaseModel):
    ts_codes: List[str] = Field(..., max_length=50)
    strategy_name: str
    start_date: str = Field(..., min_length=8, max_length=8)
    end_date: str = Field(..., min_length=8, max_length=8)
    initial_capital: float = Field(default=1000000.0, gt=0)
    commission_rate: float = Field(default=0.0003, ge=0, le=0.1)


class BacktestResult(BaseModel):
    strategy_name: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    annual_return: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    profit_trades: int
    loss_trades: int
    daily_returns: List[Dict[str, Any]] = []
    trade_records: List[TradeRecord] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
