
from datetime import date
from unittest.mock import MagicMock
import pytest

from app.models.ai_analysis import AiAnalysis
from app.models.daily_quote import DailyQuote
from app.models.notification import Notification
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.notification.notification_service import NotificationService


@pytest.fixture
def service(db_session):
    mock_feishu = MagicMock()
    mock_feishu.send_message.return_value = {
        "success": True,
        "status_code": 200,
        "error": None,
    }
    return NotificationService(db=db_session, feishu_client=mock_feishu)


@pytest.fixture
def sample_stock(db_session):
    stock = Stock(
        ts_code="000001.SZ",
        symbol="000001",
        name="平安银行",
        market="SZ",
        is_active=True,
    )
    db_session.add(stock)
    db_session.commit()
    return stock


class TestNotificationService:
    def test_send_market_overview_no_data(self, service):
        result = service.send_market_overview("2026-08-02")
        assert result["success"] is False
        assert "未找到" in result["error"]

    def test_send_market_overview_success(self, service, db_session):
        db_session.add(AiAnalysis(
            analysis_type="market_overview",
            target="market",
            analysis_date=date(2026, 8, 2),
            model_id="gpt-test",
            channel_name="Test",
            content={
                "trade_date": "20260802",
                "market_sentiment": "震荡偏强",
                "overview": "今日市场收涨",
                "indexes": [
                    {"name": "上证指数", "close": 3200, "pct_chg": 0.35},
                ],
                "hot_sectors": [
                    {"name": "电力设备", "pct_chg": 3.2, "reason": "政策利好"},
                ],
                "weak_sectors": [],
                "capital_flow": {"north_bound": "净流入23.5亿"},
                "market_volume": {"total": "9856亿", "vs_previous": "放量12%", "signal": "放量上涨"},
                "risk_tips": ["注意回调风险"],
                "tomorrow_outlook": "明日震荡偏强",
            },
            tokens_used=100,
            latency_ms=200,
        ))
        db_session.commit()

        result = service.send_market_overview("2026-08-02")
        assert result["success"] is True

        saved = db_session.query(Notification).filter(Notification.type == "market_overview").first()
        assert saved is not None
        assert saved.status == "sent"

    def test_send_stock_recommendation_success(self, service, db_session):
        db_session.add(AiAnalysis(
            analysis_type="stock_recommendation",
            target="market",
            analysis_date=date(2026, 8, 2),
            model_id="gpt-test",
            channel_name="Test",
            content={
                "recommend_date": "20260802",
                "count": 1,
                "stocks": [
                    {"rank": 1, "ts_code": "000001.SZ", "name": "平安银行", "score": 86, "grade": "A", "signal": "buy", "reason": "估值低", "risk_level": "低"},
                ],
                "market_environment": "震荡偏强",
                "disclaimer": "仅供参考",
            },
            tokens_used=100,
            latency_ms=200,
        ))
        db_session.commit()

        result = service.send_stock_recommendation("2026-08-02")
        assert result["success"] is True

    def test_send_risk_warning_skip_when_empty(self, service, db_session):
        db_session.add(AiAnalysis(
            analysis_type="risk_warning",
            target="market",
            analysis_date=date(2026, 8, 2),
            model_id="gpt-test",
            channel_name="Test",
            content={"warning_date": "20260802", "total": 0, "items": []},
            tokens_used=100,
            latency_ms=200,
        ))
        db_session.commit()

        result = service.send_risk_warning("2026-08-02")
        assert result["success"] is True
        assert result["data"]["skipped"] is True
        service.feishu.send_message.assert_not_called()

    def test_send_risk_warning_success(self, service, db_session):
        db_session.add(AiAnalysis(
            analysis_type="risk_warning",
            target="market",
            analysis_date=date(2026, 8, 2),
            model_id="gpt-test",
            channel_name="Test",
            content={
                "warning_date": "20260802",
                "total": 1,
                "severity_stats": {"高": 1},
                "items": [
                    {"ts_code": "000001.SZ", "name": "平安银行", "rule": "放量下跌", "severity": "高", "detail": "detail", "ai_analysis": "分析", "suggestion": "减仓"},
                ],
                "overall_risk": "中等",
                "summary": "summary",
            },
            tokens_used=100,
            latency_ms=200,
        ))
        db_session.commit()

        result = service.send_risk_warning("2026-08-02")
        assert result["success"] is True

        call_kwargs = service.feishu.send_message.call_args.kwargs
        assert call_kwargs["template"] == "red"

    def test_send_daily_summary_no_quotes(self, service):
        result = service.send_daily_summary("2026-08-02")
        assert result["success"] is False

    def test_send_daily_summary_success(self, service, db_session, sample_stock):
        db_session.add(DailyQuote(
            ts_code=sample_stock.ts_code,
            trade_date=date(2026, 8, 2),
            open=10.5,
            close=11.0,
            high=11.2,
            low=10.4,
            pre_close=10.5,
            pct_chg=4.76,
            vol=50000,
            amount=550000,
        ))
        db_session.commit()

        result = service.send_daily_summary("2026-08-02")
        assert result["success"] is True

    def test_send_strategy_report_no_scores(self, service):
        result = service.send_strategy_report("2026-08-02")
        assert result["success"] is False

    def test_send_strategy_report_success(self, service, db_session, sample_stock):
        db_session.add(StrategyScore(
            ts_code=sample_stock.ts_code,
            trade_date=date(2026, 8, 2),
            total_score=86.0,
            grade="A",
            signal="buy",
            group_scores={},
            strategy_details=[],
        ))
        db_session.commit()

        result = service.send_strategy_report("2026-08-02")
        assert result["success"] is True

    def test_send_manual(self, service, db_session):
        result = service.send_manual("测试标题", "测试内容")
        assert result["success"] is True

        saved = db_session.query(Notification).filter(Notification.type == "manual").first()
        assert saved is not None
        assert saved.title == "测试标题"
