
import pytest
from datetime import date
from app.services.backtest.portfolio import Portfolio
from app.services.backtest.engine import BacktestEngine


class TestPortfolio:
    def test_buy_and_sell(self):
        portfolio = Portfolio(initial_capital=100000)
        assert portfolio.buy("000001.SZ", 10.0, 1000, commission_rate=0.0003)
        position = portfolio.get_position("000001.SZ")
        assert position.volume == 1000

        assert portfolio.sell("000001.SZ", 12.0, 1000, commission_rate=0.0003)
        assert portfolio.get_position("000001.SZ").volume == 0
        assert portfolio.available_cash > 100000

    def test_buy_insufficient_cash(self):
        portfolio = Portfolio(initial_capital=1000)
        assert not portfolio.buy("000001.SZ", 100.0, 1000)

    def test_total_value(self):
        portfolio = Portfolio(initial_capital=100000)
        portfolio.buy("000001.SZ", 10.0, 1000)
        value = portfolio.get_total_value({"000001.SZ": 11.0})
        assert value > 100000


class TestBacktestEngine:
    def test_calc_max_drawdown(self):
        daily_returns = [
            {"total_value": 100},
            {"total_value": 110},
            {"total_value": 90},
            {"total_value": 95},
        ]
        dd = BacktestEngine._calc_max_drawdown(daily_returns)
        assert dd > 0

    def test_empty_trade_dates(self):
        engine = BacktestEngine()
        assert engine._get_trade_dates([], date(2024, 1, 1), date(2024, 1, 31)) == []
