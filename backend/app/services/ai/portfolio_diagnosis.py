
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.daily_quote import DailyQuote
from app.models.strategy_score import StrategyScore
from app.services.ai.ai_client import AIClient
from app.services.ai.prompts import PromptTemplate
from app.services.ai.base import save_analysis, format_json, today_str


class PortfolioDiagnosisService:
    ANALYSIS_TYPE = "portfolio_diagnosis"

    def __init__(self, db: Session = None, ai_client: AIClient = None):
        self.db = db or SessionLocal()
        self.ai_client = ai_client or AIClient(db=self.db)

    def _get_latest_close(self, ts_code: str) -> Optional[float]:
        record = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .order_by(desc(DailyQuote.trade_date))
            .first()
        )
        return record.close if record else None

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
        }

    def _enrich_positions(self, positions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        enriched = []
        for p in positions:
            ts_code = p.get("ts_code")
            close = self._get_latest_close(ts_code)
            score = self._get_latest_score(ts_code)
            enriched.append({
                **p,
                "current_price": close,
                "score": score["total_score"] if score else None,
                "signal": score["signal"] if score else None,
            })
        return enriched

    def diagnose(self, positions: List[Dict[str, Any]], model_id: Optional[str] = None) -> Dict[str, Any]:
        if not positions:
            return {"success": False, "content": {}, "error": "持仓不能为空"}

        trade_date = today_str()
        target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()

        enriched = self._enrich_positions(positions)
        stock_scores = {p["ts_code"]: {"score": p.get("score"), "signal": p.get("signal")} for p in enriched}

        user_prompt = PromptTemplate.PORTFOLIO_DIAGNOSIS_USER.format(
            diagnosis_date=trade_date,
            positions=format_json(enriched),
            stock_scores=format_json(stock_scores),
        )

        result = self.ai_client.chat_json(
            system_prompt=PromptTemplate.PORTFOLIO_DIAGNOSIS_SYSTEM,
            user_prompt=user_prompt,
            model_id=model_id,
            temperature=0.3,
        )

        if result["success"]:
            save_analysis(
                db=self.db,
                analysis_type=self.ANALYSIS_TYPE,
                target="portfolio",
                analysis_date=target_date,
                model_id=result["model"],
                channel_name=result["channel"],
                content=result["content"],
                tokens_used=result["tokens_used"],
                latency_ms=result["latency_ms"],
            )

        return result
