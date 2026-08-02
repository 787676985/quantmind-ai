
from datetime import datetime, date
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class AiAnalysisBase(BaseModel):
    analysis_type: str = Field(..., max_length=30)
    target: str = Field(..., max_length=50)
    analysis_date: date
    model_id: str = Field(..., max_length=100)
    channel_name: str = Field(..., max_length=50)
    content: Dict[str, Any] = Field(default_factory=dict)
    tokens_used: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)


class AiAnalysisResponse(AiAnalysisBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class MarketOverviewRequest(BaseModel):
    trade_date: Optional[date] = None
    model_id: Optional[str] = None


class StockAnalysisRequest(BaseModel):
    model_id: Optional[str] = None


class PortfolioDiagnosisRequest(BaseModel):
    positions: list = Field(..., min_length=1)
    model_id: Optional[str] = None


class StockRecommendationRequest(BaseModel):
    top_n: int = Field(default=10, ge=1, le=50)
    model_id: Optional[str] = None


class RiskWarningRequest(BaseModel):
    model_id: Optional[str] = None
