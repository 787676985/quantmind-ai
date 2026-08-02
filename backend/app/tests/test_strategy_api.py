
from unittest.mock import MagicMock, patch
from datetime import date
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _make_total_score(ts_code="000001.SZ", score=75.0):
    from app.schemas.strategy import TotalScore, StrategyResult
    return TotalScore(
        ts_code=ts_code,
        name="测试股票",
        total_score=score,
        grade="B",
        group_scores={"fundamental": 80, "technical": 70, "money_flow": 75, "sector": 60},
        strategy_details=[
            StrategyResult(ts_code=ts_code, strategy_name="多因子评分", score=80, signal="buy", detail={}),
        ],
        signal="buy",
        recommend="推荐",
        risk="风险",
    )


@patch("app.api.v1.strategy.create_strategy_manager")
@patch("app.api.v1.strategy._save_score")
def test_score_single_stock(mock_save, mock_create_manager):
    manager = MagicMock()
    manager.run_all.return_value = _make_total_score()
    mock_create_manager.return_value = manager

    response = client.post("/api/v1/strategy/score/000001.SZ?save_result=true")
    assert response.status_code == 200
    data = response.json()
    assert data["ts_code"] == "000001.SZ"
    assert data["total_score"] == 75.0


@patch("app.api.v1.strategy.create_strategy_manager")
@patch("app.api.v1.strategy._save_score")
def test_score_batch(mock_save, mock_create_manager):
    manager = MagicMock()
    manager.run_all.return_value = _make_total_score()
    mock_create_manager.return_value = manager

    response = client.post(
        "/api/v1/strategy/score/batch",
        json={"ts_codes": ["000001.SZ", "000002.SZ"], "save_result": True}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert data["success_count"] == 2


def test_list_strategies():
    response = client.get("/api/v1/strategy/list")
    assert response.status_code == 200
    data = response.json()
    assert "strategies" in data
    assert len(data["strategies"]) == 6


@patch("app.api.v1.strategy.create_strategy_manager")
@patch("app.api.v1.strategy._save_score")
def test_invalid_trade_date(mock_save, mock_create_manager):
    manager = MagicMock()
    manager.run_all.return_value = _make_total_score()
    mock_create_manager.return_value = manager

    response = client.post("/api/v1/strategy/score/000001.SZ?trade_date=bad-date")
    assert response.status_code == 400
