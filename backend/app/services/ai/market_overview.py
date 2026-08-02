
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.services.ai.ai_client import AIClient
from app.services.ai.prompts import PromptTemplate
from app.services.ai.base import save_analysis, format_json, today_str


class MarketOverviewService:
    ANALYSIS_TYPE = "market_overview"

    def __init__(self, db: Session = None, ai_client: AIClient = None):
        self.db = db or SessionLocal()
        self.ai_client = ai_client or AIClient(db=self.db)

    def _fetch_index_data(self, trade_date: str) -> List[Dict[str, Any]]:
        try:
            import akshare as ak
            df = ak.stock_zh_index_spot()
            if df is None or df.empty:
                return []
            df = df[df["名称"].isin(["上证指数", "深证成指", "创业板指"])]
            records = df.to_dict(orient="records")
            return [{"name": r.get("名称"), "close": r.get("最新价"), "pct_chg": r.get("涨跌幅")} for r in records]
        except Exception as e:
            app_logger.error(f"Fetch index data failed: {e}")
            return []

    def _fetch_sector_data(self, trade_date: str) -> List[Dict[str, Any]]:
        try:
            import akshare as ak
            df = ak.stock_board_industry_name_em()
            if df is None or df.empty:
                return []
            df = df.sort_values(by="涨跌幅", ascending=False)
            records = df.head(10).to_dict(orient="records")
            return [{"name": r.get("板块名称"), "pct_chg": r.get("涨跌幅")} for r in records]
        except Exception as e:
            app_logger.error(f"Fetch sector data failed: {e}")
            return []

    def _fetch_market_stats(self, trade_date: str) -> Dict[str, Any]:
        try:
            import akshare as ak
            df = ak.stock_zh_a_spot_em()
            if df is None or df.empty:
                return {}
            records = df.to_dict(orient="records")
            up = sum(1 for r in records if (r.get("涨跌幅") or 0) > 0)
            down = sum(1 for r in records if (r.get("涨跌幅") or 0) < 0)
            total_amount = sum(r.get("成交额", 0) or 0 for r in records)
            return {"up_count": up, "down_count": down, "total_amount": round(total_amount, 2)}
        except Exception as e:
            app_logger.error(f"Fetch market stats failed: {e}")
            return {}

    def _fetch_north_bound(self, trade_date: str) -> str:
        try:
            import akshare as ak
            df = ak.stock_hsgt_hist_em(symbol="沪港通")
            if df is None or df.empty:
                return "数据不可用"
            df = df.sort_values(by="日期", ascending=False)
            record = df.iloc[0].to_dict()
            inflow = record.get("当日资金流入", 0)
            return f"北向资金净流入{inflow}亿"
        except Exception as e:
            app_logger.error(f"Fetch north bound failed: {e}")
            return "数据不可用"

    def generate(self, trade_date: Optional[str] = None, model_id: Optional[str] = None) -> Dict[str, Any]:
        trade_date = trade_date or today_str()
        target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()

        index_data = self._fetch_index_data(trade_date)
        sector_data = self._fetch_sector_data(trade_date)
        market_stats = self._fetch_market_stats(trade_date)
        capital_flow = {"north_bound": self._fetch_north_bound(trade_date)}

        user_prompt = PromptTemplate.MARKET_OVERVIEW_USER.format(
            trade_date=trade_date,
            index_data=format_json(index_data),
            sector_data=format_json(sector_data),
            capital_flow=format_json(capital_flow),
            market_stats=format_json(market_stats),
        )

        result = self.ai_client.chat_json(
            system_prompt=PromptTemplate.MARKET_OVERVIEW_SYSTEM,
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
