
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class StrategyResult(BaseModel):
    ts_code: str
    strategy_name: str
    score: float = Field(..., ge=0, le=100)
    signal: str  # buy / sell / hold / neutral
    detail: Dict[str, Any] = {}
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TotalScore(BaseModel):
    ts_code: str
    name: Optional[str] = None
    total_score: float = Field(..., ge=0, le=100)
    grade: str
    group_scores: Dict[str, float] = {}
    strategy_details: List[StrategyResult] = []
    signal: str
    recommend: str = ""
    risk: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StrategyScoreResponse(BaseModel):
    ts_code: str
    name: Optional[str] = None
    trade_date: Optional[str] = None
    total_score: float
    grade: str
    signal: str
    group_scores: Dict[str, float]
    recommend: str
    risk: str
    strategy_details: List[Dict[str, Any]] = []


class BatchScoreRequest(BaseModel):
    ts_codes: List[str] = Field(..., max_length=100)
    save_result: bool = True
