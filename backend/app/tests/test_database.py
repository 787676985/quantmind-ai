
import pytest
from sqlalchemy import inspect
from app.database.session import engine
from app.database.base import Base
from app.models import (
    Stock,
    DailyQuote,
    Fundamental,
    MoneyFlow,
    StrategyScore,
    BacktestResult,
    AiChannel,
    AiModel,
    AiAnalysis,
    Notification,
)


def test_database_connection():
    with engine.connect() as conn:
        assert conn is not None


def test_tables_exist():
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    assert "stocks" in table_names
    assert "daily_quotes" in table_names
    assert "fundamentals" in table_names
    assert "money_flows" in table_names
    assert "strategy_scores" in table_names
    assert "backtest_results" in table_names
    assert "ai_channels" in table_names
    assert "ai_models" in table_names
    assert "ai_analyses" in table_names
    assert "notifications" in table_names
