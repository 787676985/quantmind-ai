
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.daily_quote import DailyQuote
from app.models.money_flow import MoneyFlow
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.ai.ai_client import AIClient
from app.services.ai.prompts import PromptTemplate
from app.services.ai.base import save_analysis, format_json, today_str


class RiskWarningService:
    ANALYSIS_TYPE = "risk_warning"

    def __init__(self, db: Session = None, ai_client: AIClient = None):
        self.db = db or SessionLocal()
        self.ai_client = ai_client or AIClient(db=self.db)

    def _get_recent_quotes(self, ts_code: str, days: int = 5) -> List[Dict[str, Any]]:
        records = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .order_by(desc(DailyQuote.trade_date))
            .limit(days)
            .all()
        )
        return [{"trade_date": r.trade_date, "close": r.close, "pct_chg": r.pct_chg, "vol": r.vol} for r in records]

    def _get_recent_scores(self, ts_code: str, days: int = 5) -> List[Dict[str, Any]]:
        records = (
            self.db.query(StrategyScore)
            .filter(StrategyScore.ts_code == ts_code)
            .order_by(desc(StrategyScore.trade_date))
            .limit(days)
            .all()
        )
        return [{"trade_date": r.trade_date, "grade": r.grade, "total_score": r.total_score} for r in records]

    def _get_recent_money_flows(self, ts_code: str, days: int = 5) -> List[Dict[str, Any]]:
        records = (
            self.db.query(MoneyFlow)
            .filter(MoneyFlow.ts_code == ts_code)
            .order_by(desc(MoneyFlow.trade_date))
            .limit(days)
            .all()
        )
        return [{"trade_date": r.trade_date, "main_net_inflow": r.main_net_inflow} for r in records]

    def _check_stock(self, ts_code: str, stock: Stock) -> List[Dict[str, Any]]:
        warnings = []
        quotes = self._get_recent_quotes(ts_code, days=5)
        scores = self._get_recent_scores(ts_code, days=5)
        flows = self._get_recent_money_flows(ts_code, days=5)

        if not quotes:
            return warnings

        latest = quotes[0]
        pct_chg = latest.get("pct_chg") or 0

        # 单日跌幅 > 5%
        if pct_chg < -5:
            warnings.append({
                "ts_code": ts_code,
                "name": stock.name,
                "rule": "单日大跌",
                "severity": "高" if pct_chg < -7 else "中",
                "detail": f"今日跌幅 {pct_chg:.2f}%，需警惕",
            })

        # 连续3日下跌且累计跌幅 > 8%
        if len(quotes) >= 3:
            consecutive_down = all((q.get("pct_chg") or 0) < 0 for q in quotes[:3])
            total_drop = sum(q.get("pct_chg") or 0 for q in quotes[:3])
            if consecutive_down and total_drop < -8:
                warnings.append({
                    "ts_code": ts_code,
                    "name": stock.name,
                    "rule": "连续下跌",
                    "severity": "高",
                    "detail": f"连续3日下跌，累计跌幅 {total_drop:.2f}%",
                })

        # 放量下跌
        if len(quotes) >= 2 and latest.get("vol"):
            avg_vol = sum(q.get("vol") or 0 for q in quotes[1:]) / len(quotes[1:])
            if avg_vol > 0:
                volume_ratio = latest.get("vol") / avg_vol
                if volume_ratio > 2 and pct_chg < -3:
                    warnings.append({
                        "ts_code": ts_code,
                        "name": stock.name,
                        "rule": "放量下跌",
                        "severity": "高",
                        "detail": f"量比 {volume_ratio:.2f}，跌幅 {pct_chg:.2f}%",
                    })

        # 资金连续3日净流出
        if len(flows) >= 3:
            consecutive_out = all((f.get("main_net_inflow") or 0) < 0 for f in flows[:3])
            if consecutive_out:
                total_out = sum(f.get("main_net_inflow") or 0 for f in flows[:3])
                warnings.append({
                    "ts_code": ts_code,
                    "name": stock.name,
                    "rule": "资金连续流出",
                    "severity": "中",
                    "detail": f"主力连续3日净流出，累计 {total_out:.0f}",
                })

        # 评分从 S/A 降至 C/D
        if len(scores) >= 2:
            latest_grade = scores[0].get("grade")
            prev_grade = scores[1].get("grade")
            if prev_grade in ("S", "A") and latest_grade in ("C", "D"):
                warnings.append({
                    "ts_code": ts_code,
                    "name": stock.name,
                    "rule": "评分骤降",
                    "severity": "中",
                    "detail": f"评分从 {prev_grade} 降至 {latest_grade}",
                })

        return warnings

    def check_rule_based(self) -> List[Dict[str, Any]]:
        stocks = self.db.query(Stock).filter(Stock.is_active == True).all()
        warnings = []
        for stock in stocks:
            try:
                warnings.extend(self._check_stock(stock.ts_code, stock))
            except Exception as e:
                app_logger.error(f"Risk check failed for {stock.ts_code}: {e}")
        return warnings

    def analyze(self, warnings: Optional[List[Dict[str, Any]]] = None, model_id: Optional[str] = None) -> Dict[str, Any]:
        if warnings is None:
            warnings = self.check_rule_based()

        trade_date = today_str()
        target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()

        if not warnings:
            result = {
                "success": True,
                "content": {
                    "warning_date": trade_date,
                    "total": 0,
                    "severity_stats": {},
                    "items": [],
                    "overall_risk": "低",
                    "summary": "今日未触发任何风险预警",
                },
                "model": "",
                "channel": "",
                "tokens_used": 0,
                "latency_ms": 0,
                "error": None,
            }
            save_analysis(
                db=self.db,
                analysis_type=self.ANALYSIS_TYPE,
                target="market",
                analysis_date=target_date,
                model_id="",
                channel_name="",
                content=result["content"],
            )
            return result

        user_prompt = PromptTemplate.RISK_WARNING_USER.format(
            warning_date=trade_date,
            warnings=format_json(warnings),
        )

        result = self.ai_client.chat_json(
            system_prompt=PromptTemplate.RISK_WARNING_SYSTEM,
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
