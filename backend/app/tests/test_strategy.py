
import pytest
from datetime import date
from app.services.strategy.strategies.multi_factor import MultiFactorStrategy
from app.services.strategy.strategies.ma_strategy import MAStrategy
from app.services.strategy.strategies.macd_strategy import MACDStrategy
from app.services.strategy.strategies.volume_breakout import VolumeBreakoutStrategy
from app.services.strategy.strategies.money_flow_strategy import MoneyFlowStrategy
from app.services.strategy.strategies.sector_rotation import SectorRotationStrategy
from app.services.strategy.scoring import ScoringEngine
from app.schemas.strategy import StrategyResult


def _quote(trade_date: str, close: float, **kwargs):
    return {
        "trade_date": trade_date,
        "open": kwargs.get("open", close * 0.99),
        "close": close,
        "high": kwargs.get("high", close * 1.01),
        "low": kwargs.get("low", close * 0.98),
        "pre_close": kwargs.get("pre_close", close * 0.99),
        "vol": kwargs.get("vol", 10000),
        "amount": kwargs.get("amount", 100000),
    }


def _build_quotes(n: int, start_close: float = 10.0):
    quotes = []
    close = start_close
    for i in range(n):
        d = (20260101 + i)
        quotes.append(_quote(str(d), close))
        close *= 1.01
    return quotes[::-1]


class TestMultiFactorStrategy:
    def test_perfect_fundamentals(self):
        strategy = MultiFactorStrategy()
        fundamentals = [{
            "roe": 25,
            "net_profit_yoy": 35,
            "revenue_yoy": 25,
            "gross_margin": 55,
            "pe": 15,
            "pb": 2,
        }]
        result = strategy.calculate("000001.SZ", [], fundamentals, [])
        assert result.score > 90
        assert result.signal == "buy"

    def test_poor_fundamentals(self):
        strategy = MultiFactorStrategy()
        fundamentals = [{
            "roe": 0,
            "net_profit_yoy": -10,
            "revenue_yoy": -5,
            "gross_margin": 5,
            "pe": 80,
            "pb": 8,
        }]
        result = strategy.calculate("000001.SZ", [], fundamentals, [])
        assert result.score < 50
        assert result.signal == "sell"


class TestMAStrategy:
    def test_bullish_arrangement(self):
        quotes = _build_quotes(60)
        strategy = MAStrategy()
        result = strategy.calculate("000001.SZ", quotes, [], [])
        assert result.score >= 0
        assert result.signal in ("buy", "hold", "sell")
        assert "ma5" in result.detail

    def test_insufficient_data(self):
        strategy = MAStrategy()
        result = strategy.calculate("000001.SZ", _build_quotes(10), [], [])
        assert result.score == 50.0
        assert result.signal == "hold"


class TestMACDStrategy:
    def test_calculation(self):
        quotes = _build_quotes(60)
        strategy = MACDStrategy()
        result = strategy.calculate("000001.SZ", quotes, [], [])
        assert "dif" in result.detail
        assert "dea" in result.detail
        assert "macd" in result.detail

    def test_insufficient_data(self):
        strategy = MACDStrategy()
        result = strategy.calculate("000001.SZ", _build_quotes(10), [], [])
        assert result.score == 50.0


class TestVolumeBreakoutStrategy:
    def test_breakout(self):
        quotes = _build_quotes(60)
        quotes[0]["vol"] = 100000
        quotes[0]["close"] = quotes[0]["close"] * 1.06
        strategy = VolumeBreakoutStrategy()
        result = strategy.calculate("000001.SZ", quotes, [], [])
        assert result.score >= 0

    def test_insufficient_data(self):
        strategy = VolumeBreakoutStrategy()
        result = strategy.calculate("000001.SZ", _build_quotes(10), [], [])
        assert result.score == 50.0


class TestMoneyFlowStrategy:
    def test_strong_inflow(self):
        flows = []
        for i in range(5):
            flows.append({
                "trade_date": str(20260110 - i),
                "main_net_inflow": 1000000,
                "main_net_inflow_pct": 12,
                "super_large_net_inflow": 500000,
            })
        strategy = MoneyFlowStrategy()
        result = strategy.calculate("000001.SZ", [], [], flows)
        assert result.score > 70
        assert result.signal == "buy"

    def test_outflow(self):
        flows = [{
            "trade_date": "20260110",
            "main_net_inflow": -1000000,
            "main_net_inflow_pct": -8,
            "super_large_net_inflow": -500000,
        }]
        strategy = MoneyFlowStrategy()
        result = strategy.calculate("000001.SZ", [], [], flows)
        assert result.score < 50


class TestSectorRotationStrategy:
    def test_missing_data_returns_neutral(self):
        strategy = SectorRotationStrategy()
        result = strategy.calculate("000001.SZ", [], [], [])
        assert result.score == 50.0
        assert result.signal == "hold"


class TestScoringEngine:
    def test_total_score_weighted(self):
        engine = ScoringEngine()
        results = [
            StrategyResult(ts_code="000001.SZ", strategy_name="多因子评分", score=80, signal="buy", detail={}),
            StrategyResult(ts_code="000001.SZ", strategy_name="均线策略", score=70, signal="buy", detail={}),
            StrategyResult(ts_code="000001.SZ", strategy_name="MACD策略", score=60, signal="hold", detail={}),
            StrategyResult(ts_code="000001.SZ", strategy_name="放量突破", score=50, signal="hold", detail={}),
            StrategyResult(ts_code="000001.SZ", strategy_name="资金流入", score=90, signal="buy", detail={}),
            StrategyResult(ts_code="000001.SZ", strategy_name="板块轮动", score=50, signal="hold", detail={}),
        ]
        total = engine.calculate_total_score("000001.SZ", results, name="测试股票")
        assert 0 <= total.total_score <= 100
        assert total.grade in ("S", "A", "B", "C", "D")
        assert total.signal in ("strong_buy", "buy", "hold", "sell", "strong_sell")
        assert "fundamental" in total.group_scores

    def test_empty_results(self):
        engine = ScoringEngine()
        total = engine.calculate_total_score("000001.SZ", [], name="测试")
        assert total.total_score == 0.0
        assert total.grade == "D"
