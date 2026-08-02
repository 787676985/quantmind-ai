
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.daily_quote import DailyQuote
from app.models.fundamental import Fundamental
from app.models.money_flow import MoneyFlow
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.ai.ai_client import AIClient
from app.services.ai.prompts import PromptTemplate
from app.services.ai.base import save_analysis, format_json, today_str


class StockAnalysisService:
    ANALYSIS_TYPE = "stock_analysis"

    def __init__(self, db: Session = None, ai_client: AIClient = None):
        self.db = db or SessionLocal()
        self.ai_client = ai_client or AIClient(db=self.db)

    def _get_stock(self, ts_code: str) -> Optional[Stock]:
        return self.db.query(Stock).filter(Stock.ts_code == ts_code).first()

    def _get_quotes(self, ts_code: str, days: int = 60) -> List[Dict[str, Any]]:
        records = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .order_by(desc(DailyQuote.trade_date))
            .limit(days)
            .all()
        )
        return [{k: v for k, v in r.__dict__.items() if not k.startswith("_")} for r in records]

    def _get_fundamentals(self, ts_code: str) -> List[Dict[str, Any]]:
        records = (
            self.db.query(Fundamental)
            .filter(Fundamental.ts_code == ts_code)
            .order_by(desc(Fundamental.trade_date))
            .limit(1)
            .all()
        )
        return [{k: v for k, v in r.__dict__.items() if not k.startswith("_")} for r in records]

    def _get_money_flows(self, ts_code: str, days: int = 5) -> List[Dict[str, Any]]:
        records = (
            self.db.query(MoneyFlow)
            .filter(MoneyFlow.ts_code == ts_code)
            .order_by(desc(MoneyFlow.trade_date))
            .limit(days)
            .all()
        )
        return [{k: v for k, v in r.__dict__.items() if not k.startswith("_")} for r in records]

    def _get_latest_score(self, ts_code: str) -> Optional[Dict[str, Any]]:
        record = (
            self.db.query(StrategyScore)
            .filter(StrategyScore.ts_code == ts_code)
            .order_by(desc(StrategyScore.trade_date))
            .first()
        )
        if not record:
            return None
        return {
            "total_score": record.total_score,
            "grade": record.grade,
            "signal": record.signal,
            "group_scores": record.group_scores,
            "recommend": record.recommend,
            "risk": record.risk,
        }

    def analyze(self, ts_code: str, model_id: Optional[str] = None) -> Dict[str, Any]:
        stock = self._get_stock(ts_code)
        if not stock:
            return {"success": False, "content": {}, "error": "股票不存在"}

        trade_date = today_str()
        target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()

        quotes = self._get_quotes(ts_code)
        fundamentals = self._get_fundamentals(ts_code)
        money_flows = self._get_money_flows(ts_code)
        score = self._get_latest_score(ts_code) or {}

        user_prompt = PromptTemplate.STOCK_ANALYSIS_USER.format(
            ts_code=ts_code,
            name=stock.name,
            trade_date=trade_date,
            strategy_score=format_json(score),
            quotes=format_json(quotes),
            fundamentals=format_json(fundamentals),
            money_flows=format_json(money_flows),
            industry=stock.industry or "未知",
        )

        result = self.ai_client.chat_json(
            system_prompt=PromptTemplate.STOCK_ANALYSIS_SYSTEM,
            user_prompt=user_prompt,
            model_id=model_id,
            temperature=0.3,
        )

        if result["success"]:
            save_analysis(
                db=self.db,
                analysis_type=self.ANALYSIS_TYPE,
                target=ts_code,
                analysis_date=target_date,
                model_id=result["model"],
                channel_name=result["channel"],
                content=result["content"],
                tokens_used=result["tokens_used"],
                latency_ms=result["latency_ms"],
            )

        return result
