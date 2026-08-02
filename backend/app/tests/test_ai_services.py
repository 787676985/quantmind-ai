
from datetime import date, datetime
from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from app.models.ai_analysis import AiAnalysis
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel
from app.models.daily_quote import DailyQuote
from app.models.fundamental import Fundamental
from app.models.money_flow import MoneyFlow
from app.models.stock import Stock
from app.models.strategy_score import StrategyScore
from app.services.ai.market_overview import MarketOverviewService
from app.services.ai.portfolio_diagnosis import PortfolioDiagnosisService
from app.services.ai.risk_warning import RiskWarningService
from app.services.ai.stock_analysis import StockAnalysisService
from app.services.ai.stock_recommendation import StockRecommendationService


@pytest.fixture
def ai_channel_and_model(db_session):
    channel = AiChannel(
        name="TestChannel",
        protocol="openai_compatible",
        base_url="https://example.com/v1",
        api_key="sk-test",
    )
    db_session.add(channel)
    db_session.commit()
    db_session.refresh(channel)

    model = AiModel(
        channel_id=channel.id,
        model_id="gpt-test",
        display_name="GPT Test",
        is_active=True,
        is_default=True,
    )
    db_session.add(model)
    db_session.commit()
    return channel, model


@pytest.fixture
def sample_stock(db_session):
    stock = Stock(
        ts_code="000001.SZ",
        symbol="000001",
        name="平安银行",
        market="SZ",
        industry="银行",
        is_active=True,
    )
    db_session.add(stock)
    db_session.commit()
    return stock


@pytest.fixture
def sample_quote(db_session, sample_stock):
    quote = DailyQuote(
        ts_code=sample_stock.ts_code,
        trade_date=date.today(),
        open=10.5,
        close=11.0,
        high=11.2,
        low=10.4,
        pre_close=10.5,
        pct_chg=4.76,
        vol=50000,
        amount=550000,
    )
    db_session.add(quote)
    db_session.commit()
    return quote


@pytest.fixture
def sample_fundamental(db_session, sample_stock):
    fundamental = Fundamental(
        ts_code=sample_stock.ts_code,
        trade_date=date.today(),
        pe=5.2,
        pb=0.8,
    )
    db_session.add(fundamental)
    db_session.commit()
    return fundamental


@pytest.fixture
def sample_money_flow(db_session, sample_stock):
    flow = MoneyFlow(
        ts_code=sample_stock.ts_code,
        trade_date=date.today(),
        main_net_inflow=1000000,
    )
    db_session.add(flow)
    db_session.commit()
    return flow


@pytest.fixture
def sample_score(db_session, sample_stock):
    score = StrategyScore(
        ts_code=sample_stock.ts_code,
        trade_date=date.today(),
        total_score=86.0,
        grade="A",
        signal="buy",
        group_scores={"fundamental": 90, "technical": 80},
        strategy_details=[{"name": "多因子", "score": 90}],
    )
    db_session.add(score)
    db_session.commit()
    return score


@pytest.fixture
def mock_ai_client():
    client = MagicMock()
    return client


def _market_json():
    return {
        "success": True,
        "content": {
            "trade_date": "2026-08-02",
            "market_sentiment": "震荡偏强",
            "overview": "overview",
            "indexes": [],
            "hot_sectors": [],
            "weak_sectors": [],
            "capital_flow": {},
            "market_volume": {},
            "risk_tips": [],
            "tomorrow_outlook": "outlook",
        },
        "model": "gpt-test",
        "channel": "TestChannel",
        "tokens_used": 100,
        "latency_ms": 200,
        "error": None,
    }


class TestMarketOverviewService:
    @patch("akshare.stock_zh_index_spot")
    @patch("akshare.stock_board_industry_name_em")
    @patch("akshare.stock_zh_a_spot_em")
    @patch("akshare.stock_hsgt_hist_em")
    def test_generate_saves_analysis(
        self,
        mock_north,
        mock_spot,
        mock_board,
        mock_index,
        db_session,
        ai_channel_and_model,
        mock_ai_client,
    ):
        mock_index.return_value = pd.DataFrame({
            "名称": ["上证指数", "深证成指", "创业板指"],
            "最新价": [3200.0, 10800.0, 2150.0],
            "涨跌幅": [0.35, 0.52, 0.68],
        })
        mock_board.return_value = pd.DataFrame({
            "板块名称": ["电力设备", "房地产"],
            "涨跌幅": [3.2, -2.1],
        })
        mock_spot.return_value = pd.DataFrame({
            "涨跌幅": [1.0, -0.5],
            "成交额": [100000, 200000],
        })
        mock_north.return_value = pd.DataFrame({
            "日期": ["2026-08-01"],
            "当日资金流入": [23.5],
        })

        mock_ai_client.chat_json.return_value = _market_json()

        service = MarketOverviewService(db=db_session, ai_client=mock_ai_client)
        result = service.generate(trade_date="2026-08-02")

        assert result["success"] is True
        assert result["content"]["trade_date"] == "2026-08-02"
        mock_ai_client.chat_json.assert_called_once()

        saved = db_session.query(AiAnalysis).filter(
            AiAnalysis.analysis_type == "market_overview"
        ).first()
        assert saved is not None
        assert saved.target == "market"


class TestStockAnalysisService:
    def test_analyze_stock_not_found(self, db_session, mock_ai_client):
        service = StockAnalysisService(db=db_session, ai_client=mock_ai_client)
        result = service.analyze("999999.SZ")
        assert result["success"] is False
        assert "股票不存在" in result["error"]

    def test_analyze_saves_result(
        self,
        db_session,
        sample_stock,
        sample_quote,
        sample_fundamental,
        sample_money_flow,
        sample_score,
        mock_ai_client,
    ):
        mock_ai_client.chat_json.return_value = {
            "success": True,
            "content": {
                "ts_code": sample_stock.ts_code,
                "name": sample_stock.name,
                "score": 86,
                "grade": "A",
                "signal": "buy",
            },
            "model": "gpt-test",
            "channel": "TestChannel",
            "tokens_used": 50,
            "latency_ms": 100,
            "error": None,
        }

        service = StockAnalysisService(db=db_session, ai_client=mock_ai_client)
        result = service.analyze(sample_stock.ts_code)

        assert result["success"] is True
        assert result["content"]["score"] == 86

        saved = db_session.query(AiAnalysis).filter(
            AiAnalysis.analysis_type == "stock_analysis",
            AiAnalysis.target == sample_stock.ts_code,
        ).first()
        assert saved is not None
        assert saved.content["grade"] == "A"


class TestPortfolioDiagnosisService:
    def test_diagnose_saves_result(
        self,
        db_session,
        sample_stock,
        sample_quote,
        sample_score,
        mock_ai_client,
    ):
        mock_ai_client.chat_json.return_value = {
            "success": True,
            "content": {
                "diagnosis_date": "2026-08-02",
                "summary": {"total_value": 50000},
                "positions": [],
                "overall_advice": "advice",
                "risk_warnings": [],
                "rebalance": [],
            },
            "model": "gpt-test",
            "channel": "TestChannel",
            "tokens_used": 80,
            "latency_ms": 150,
            "error": None,
        }

        service = PortfolioDiagnosisService(db=db_session, ai_client=mock_ai_client)
        positions = [
            {"ts_code": sample_stock.ts_code, "name": sample_stock.name, "cost": 10.5, "volume": 1000},
        ]
        result = service.diagnose(positions)

        assert result["success"] is True
        assert result["content"]["summary"]["total_value"] == 50000

        saved = db_session.query(AiAnalysis).filter(
            AiAnalysis.analysis_type == "portfolio_diagnosis"
        ).first()
        assert saved is not None

    def test_diagnose_empty_positions(self, db_session, mock_ai_client):
        service = PortfolioDiagnosisService(db=db_session, ai_client=mock_ai_client)
        result = service.diagnose([])
        assert result["success"] is False
        assert "持仓不能为空" in result["error"]


class TestStockRecommendationService:
    def test_recommend_saves_result(
        self,
        db_session,
        sample_stock,
        sample_score,
        mock_ai_client,
    ):
        mock_ai_client.chat_json.return_value = {
            "success": True,
            "content": {
                "recommend_date": "2026-08-02",
                "count": 1,
                "stocks": [
                    {
                        "rank": 1,
                        "ts_code": sample_stock.ts_code,
                        "name": sample_stock.name,
                        "score": 86,
                        "reason": "test",
                    }
                ],
                "market_environment": "震荡",
                "disclaimer": " disclaimer",
            },
            "model": "gpt-test",
            "channel": "TestChannel",
            "tokens_used": 60,
            "latency_ms": 120,
            "error": None,
        }

        service = StockRecommendationService(db=db_session, ai_client=mock_ai_client)
        result = service.recommend(top_n=1)

        assert result["success"] is True
        assert result["content"]["count"] == 1

        saved = db_session.query(AiAnalysis).filter(
            AiAnalysis.analysis_type == "stock_recommendation"
        ).first()
        assert saved is not None


class TestRiskWarningService:
    def test_check_rule_based(self, db_session, sample_stock):
        # 触发单日大跌规则
        quote = DailyQuote(
            ts_code=sample_stock.ts_code,
            trade_date=date.today(),
            close=9.5,
            pct_chg=-6.0,
            vol=10000,
        )
        db_session.add(quote)
        db_session.commit()

        service = RiskWarningService(db=db_session)
        warnings = service.check_rule_based()
        assert len(warnings) >= 1
        assert any(w["rule"] == "单日大跌" for w in warnings)

    def test_analyze_no_warnings(self, db_session, mock_ai_client):
        service = RiskWarningService(db=db_session, ai_client=mock_ai_client)
        result = service.analyze(warnings=[])

        assert result["success"] is True
        assert result["content"]["total"] == 0
        mock_ai_client.chat_json.assert_not_called()

    def test_analyze_with_warnings_saves_result(self, db_session, mock_ai_client):
        warnings = [
            {
                "ts_code": "000001.SZ",
                "name": "平安银行",
                "rule": "放量下跌",
                "severity": "高",
                "detail": "detail",
            }
        ]
        mock_ai_client.chat_json.return_value = {
            "success": True,
            "content": {
                "warning_date": "2026-08-02",
                "total": 1,
                "severity_stats": {"高": 1},
                "items": [],
                "overall_risk": "中等",
                "summary": "summary",
            },
            "model": "gpt-test",
            "channel": "TestChannel",
            "tokens_used": 70,
            "latency_ms": 130,
            "error": None,
        }

        service = RiskWarningService(db=db_session, ai_client=mock_ai_client)
        result = service.analyze(warnings=warnings)

        assert result["success"] is True
        assert result["content"]["total"] == 1

        saved = db_session.query(AiAnalysis).filter(
            AiAnalysis.analysis_type == "risk_warning"
        ).first()
        assert saved is not None
