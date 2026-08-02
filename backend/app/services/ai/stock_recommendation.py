
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.ai.ai_client import AIClient
from app.services.ai.prompts import PromptTemplate
from app.services.ai.base import save_analysis, format_json, today_str


class StockRecommendationService:
    ANALYSIS_TYPE = "stock_recommendation"

    def __init__(self, db: Session = None, ai_client: AIClient = None):
        self.db = db or SessionLocal()
        self.ai_client = ai_client or AIClient(db=self.db)

    def _get_top_candidates(self, limit: int) -> List[Dict[str, Any]]:
        records = (
            self.db.query(StrategyScore)
            .order_by(desc(StrategyScore.trade_date), desc(StrategyScore.total_score))
            .limit(limit * 2)
            .all()
        )

        latest_date = records[0].trade_date if records else None
        if not latest_date:
            return []

        candidates = [r for r in records if r.trade_date == latest_date]
        seen = set()
        result = []
        for r in candidates:
            if r.ts_code in seen:
                continue
            seen.add(r.ts_code)
            stock = self.db.query(Stock).filter(Stock.ts_code == r.ts_code).first()
            result.append({
                "ts_code": r.ts_code,
                "name": stock.name if stock else r.ts_code,
                "score": r.total_score,
                "grade": r.grade,
                "signal": r.signal,
                "industry": stock.industry if stock else None,
            })
            if len(result) >= limit:
                break
        return result

    def recommend(self, top_n: int = 10, model_id: Optional[str] = None) -> Dict[str, Any]:
        trade_date = today_str()
        target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()

        candidates = self._get_top_candidates(top_n)
        if not candidates:
            return {"success": False, "content": {}, "error": "没有可用的策略评分数据"}

        user_prompt = PromptTemplate.STOCK_RECOMMENDATION_USER.format(
            recommend_date=trade_date,
            candidates=format_json(candidates),
            top_n=top_n,
        )

        result = self.ai_client.chat_json(
            system_prompt=PromptTemplate.STOCK_RECOMMENDATION_SYSTEM,
            user_prompt=user_prompt,
            model_id=model_id,
            temperature=0.3,
        )

        if result["success"]:
            save_analysis(
                db=self.db,
                analysis_type=self.ANALYSIS_TYPE,
                target="market",
                analysis_date=target_date,
                model_id=result["model"],
                channel_name=result["channel"],
                content=result["content"],
                tokens_used=result["tokens_used"],
                latency_ms=result["latency_ms"],
            )

        return result
