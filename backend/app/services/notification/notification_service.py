
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.ai_analysis import AiAnalysis
from app.models.daily_quote import DailyQuote
from app.models.notification import Notification
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.data_source.tushare_client import TushareClient
from app.services.notification.feishu_client import FeishuClient
from app.services.notification.message_templates import MessageTemplates


class NotificationService:
    def __init__(
        self,
        db: Session = None,
        feishu_client: FeishuClient = None,
    ):
        self.db = db or SessionLocal()
        self.feishu = feishu_client or FeishuClient()

    def _today_str(self, fmt: str = "%Y-%m-%d") -> str:
        return datetime.now().strftime(fmt)

    def _today_compact(self) -> str:
        return datetime.now().strftime("%Y%m%d")

    def _parse_date(self, date_str: Optional[str]) -> date:
        if date_str is None:
            return datetime.now().date()
        return datetime.strptime(date_str, "%Y-%m-%d").date()

    def _find_analysis(self, analysis_type: str, target: str, analysis_date: date) -> Optional[AiAnalysis]:
        return (
            self.db.query(AiAnalysis)
            .filter(
                AiAnalysis.analysis_type == analysis_type,
                AiAnalysis.target == target,
                AiAnalysis.analysis_date == analysis_date,
            )
            .first()
        )

    def _send_with_template(
        self,
        ntype: str,
        template_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        result = self.feishu.send_message(
            title=template_result["title"],
            content=template_result["content"],
            ntype=ntype,
            use_card=True,
            template=template_result.get("template", "blue"),
        )
        return result

    def send_market_overview(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = self._parse_date(date_str)
        record = self._find_analysis("market_overview", "market", target_date)
        if not record:
            app_logger.warning(f"No market overview found for {target_date}")
            return {"success": False, "error": f"未找到 {target_date} 的市场总览"}

        template_result = MessageTemplates.market_overview(record.content)
        result = self._send_with_template("market_overview", template_result)
        app_logger.info(f"Market overview notification: {result}")
        return result

    def send_stock_recommendation(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = self._parse_date(date_str)
        record = self._find_analysis("stock_recommendation", "market", target_date)
        if not record:
            app_logger.warning(f"No stock recommendation found for {target_date}")
            return {"success": False, "error": f"未找到 {target_date} 的选股推荐"}

        template_result = MessageTemplates.stock_recommendation(record.content)
        result = self._send_with_template("stock_recommendation", template_result)
        app_logger.info(f"Stock recommendation notification: {result}")
        return result

    def send_risk_warning(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = self._parse_date(date_str)
        record = self._find_analysis("risk_warning", "market", target_date)
        if not record:
            app_logger.warning(f"No risk warning found for {target_date}")
            return {"success": False, "error": f"未找到 {target_date} 的风险预警"}

        content = record.content
        if content.get("total", 0) == 0:
            app_logger.info("No risk warnings today, skip notification")
            return {"success": True, "data": {"skipped": True, "reason": "今日无预警"}}

        template_result = MessageTemplates.risk_warning(content)
        result = self._send_with_template("risk_warning", template_result)
        app_logger.info(f"Risk warning notification: {result}")
        return result

    def send_daily_summary(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = self._parse_date(date_str)
        today_compact = target_date.strftime("%Y%m%d")

        # 获取当日行情
        quotes = (
            self.db.query(DailyQuote, Stock)
            .join(Stock, DailyQuote.ts_code == Stock.ts_code)
            .filter(DailyQuote.trade_date == target_date)
            .all()
        )

        if not quotes:
            app_logger.warning(f"No daily quotes found for {target_date}")
            return {"success": False, "error": f"未找到 {target_date} 的行情数据"}

        sorted_by_pct = sorted(quotes, key=lambda x: x[0].pct_chg or 0, reverse=True)
        top_gainers = [
            {"name": q[1].name, "ts_code": q[0].ts_code, "pct_chg": q[0].pct_chg}
            for q in sorted_by_pct[:5]
        ]
        top_losers = [
            {"name": q[1].name, "ts_code": q[0].ts_code, "pct_chg": q[0].pct_chg}
            for q in sorted_by_pct[-5:]
        ]

        # 尝试获取市场总览作为摘要
        market_summary = "今日市场行情已收盘"
        overview = self._find_analysis("market_overview", "market", target_date)
        if overview:
            market_summary = overview.content.get("overview", market_summary)

        # 明日关注：使用选股推荐前五
        tomorrow_focus = "关注今日强势股持续性及成交量变化"
        recommend = self._find_analysis("stock_recommendation", "market", target_date)
        if recommend:
            stocks = recommend.content.get("stocks", [])[:3]
            if stocks:
                tomorrow_focus = "、".join(f"{s.get('name', '')}（{s.get('ts_code', '')}）" for s in stocks)

        # 策略信号变化
        signal_changes = self._get_signal_changes(target_date)

        template_result = MessageTemplates.daily_summary(
            date=today_compact,
            market_summary=market_summary,
            top_gainers=top_gainers,
            top_losers=top_losers,
            tomorrow_focus=tomorrow_focus,
            signal_changes=signal_changes,
        )
        result = self._send_with_template("daily_summary", template_result)
        app_logger.info(f"Daily summary notification: {result}")
        return result

    def _get_signal_changes(self, target_date: date) -> str:
        try:
            prev_date = target_date - timedelta(days=1)
            latest = (
                self.db.query(StrategyScore)
                .filter(StrategyScore.trade_date == target_date)
                .all()
            )
            previous = (
                self.db.query(StrategyScore)
                .filter(StrategyScore.trade_date == prev_date)
                .all()
            )
            if not latest:
                return "今日暂无策略评分数据"

            prev_map = {p.ts_code: p.signal for p in previous}
            changes = []
            for score in latest:
                prev_signal = prev_map.get(score.ts_code)
                if prev_signal and prev_signal != score.signal:
                    changes.append(f"{score.ts_code}：{prev_signal} → {score.signal}")
            return "\n".join(changes) if changes else "今日无显著信号变化"
        except Exception as e:
            app_logger.error(f"Get signal changes failed: {e}")
            return "信号变化获取失败"

    def send_strategy_report(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = self._parse_date(date_str)
        today_compact = target_date.strftime("%Y%m%d")

        scores = (
            self.db.query(StrategyScore)
            .filter(StrategyScore.trade_date == target_date)
            .all()
        )
        if not scores:
            app_logger.warning(f"No strategy scores found for {target_date}")
            return {"success": False, "error": f"未找到 {target_date} 的策略评分"}

        grade_counts = {"S": 0, "A": 0, "B": 0, "C": 0, "D": 0}
        for s in scores:
            grade_counts[s.grade] = grade_counts.get(s.grade, 0) + 1

        sorted_scores = sorted(scores, key=lambda x: x.total_score, reverse=True)
        top_10 = [
            {"name": self._get_stock_name(s.ts_code), "ts_code": s.ts_code, "total_score": s.total_score}
            for s in sorted_scores[:10]
        ]
        bottom_5 = [
            {"name": self._get_stock_name(s.ts_code), "ts_code": s.ts_code, "total_score": s.total_score}
            for s in sorted_scores[-5:]
        ]

        prev_date = target_date - timedelta(days=1)
        previous_scores = {
            s.ts_code: s.total_score
            for s in self.db.query(StrategyScore).filter(StrategyScore.trade_date == prev_date).all()
        }

        changes = []
        for s in scores:
            prev_score = previous_scores.get(s.ts_code)
            if prev_score is not None:
                changes.append({
                    "name": self._get_stock_name(s.ts_code),
                    "ts_code": s.ts_code,
                    "score_change": s.total_score - prev_score,
                })

        risers = sorted(changes, key=lambda x: x["score_change"], reverse=True)[:5]
        fallers = sorted(changes, key=lambda x: x["score_change"])[:5]

        template_result = MessageTemplates.strategy_report(
            date=today_compact,
            total_stocks=len(scores),
            grade_counts=grade_counts,
            top_10=top_10,
            bottom_5=bottom_5,
            risers=risers,
            fallers=fallers,
        )
        result = self._send_with_template("strategy_report", template_result)
        app_logger.info(f"Strategy report notification: {result}")
        return result

    def _get_stock_name(self, ts_code: str) -> str:
        stock = self.db.query(Stock).filter(Stock.ts_code == ts_code).first()
        return stock.name if stock else ts_code

    def send_manual(self, title: str, content: str) -> Dict[str, Any]:
        template_result = MessageTemplates.manual(title, content)
        result = self._send_with_template("manual", template_result)
        app_logger.info(f"Manual notification: {result}")
        return result

    def send_all(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        results = {}
        for method_name in [
            "send_market_overview",
            "send_stock_recommendation",
            "send_risk_warning",
            "send_daily_summary",
            "send_strategy_report",
        ]:
            try:
                method = getattr(self, method_name)
                results[method_name] = method(date_str)
            except Exception as e:
                app_logger.error(f"Send all failed for {method_name}: {e}")
                results[method_name] = {"success": False, "error": str(e)}
        return {"success": True, "data": results}
