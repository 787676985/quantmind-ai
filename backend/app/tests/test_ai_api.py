
from datetime import date
from unittest.mock import MagicMock, patch
import pytest

from app.models.ai_analysis import AiAnalysis
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel


@pytest.fixture
def api_channel(db_session):
    channel = AiChannel(
        name="APIChannel",
        protocol="openai_compatible",
        base_url="https://api.example.com/v1",
        api_key="sk-api-secret-key",
    )
    db_session.add(channel)
    db_session.commit()
    db_session.refresh(channel)
    return channel


@pytest.fixture
def api_model(db_session, api_channel):
    model = AiModel(
        channel_id=api_channel.id,
        model_id="gpt-api",
        display_name="GPT API",
        is_active=True,
        is_default=True,
    )
    db_session.add(model)
    db_session.commit()
    db_session.refresh(model)
    return model


class TestAIChannelAPI:
    def test_list_channels_empty(self, client):
        response = client.get("/api/v1/ai/channels")
        assert response.status_code == 200
        assert response.json()["data"] == []

    def test_create_and_get_channel(self, client):
        response = client.post("/api/v1/ai/channels", json={
            "name": "NewChannel",
            "protocol": "openai_compatible",
            "base_url": "https://new.example.com/v1",
            "api_key": "sk-new-secret",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "NewChannel"
        assert "***" in data["api_key"]
        assert "secret" not in data["api_key"]

        channel_id = data["id"]
        response = client.get(f"/api/v1/ai/channels/{channel_id}")
        assert response.status_code == 200
        assert response.json()["name"] == "NewChannel"

    def test_update_channel(self, client, api_channel):
        response = client.put(f"/api/v1/ai/channels/{api_channel.id}", json={
            "name": "UpdatedChannel",
        })
        assert response.status_code == 200
        assert response.json()["name"] == "UpdatedChannel"

    def test_delete_channel(self, client, api_channel):
        response = client.delete(f"/api/v1/ai/channels/{api_channel.id}")
        assert response.status_code == 200
        assert response.json()["success"] is True

        response = client.get(f"/api/v1/ai/channels/{api_channel.id}")
        assert response.status_code == 404

    def test_test_channel_no_key(self, client, db_session, api_channel):
        api_channel.api_key = ""
        db_session.commit()
        response = client.post(f"/api/v1/ai/channels/{api_channel.id}/test")
        assert response.status_code == 200
        assert response.json()["success"] is False

    @patch("app.services.ai.ai_client.AIClient")
    def test_test_channel_success(self, mock_client_cls, client, api_channel):
        mock_instance = MagicMock()
        mock_instance.test_connection.return_value = {
            "success": True,
            "message": "ok",
            "models_found": 5,
        }
        mock_client_cls.return_value = mock_instance

        response = client.post(f"/api/v1/ai/channels/{api_channel.id}/test")
        assert response.status_code == 200
        assert response.json()["success"] is True
        assert response.json()["models_found"] == 5

    @patch("app.services.ai.ai_client.AIClient")
    def test_discover_models(self, mock_client_cls, client, api_channel):
        mock_instance = MagicMock()
        mock_instance.discover_models.return_value = {
            "success": True,
            "models": [
                {"id": "m1", "display_name": "M1"},
                {"id": "m2", "display_name": "M2"},
            ],
        }
        mock_client_cls.return_value = mock_instance

        response = client.post(f"/api/v1/ai/channels/{api_channel.id}/discover")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["models_found"] == 2


class TestAIModelAPI:
    def test_list_models(self, client, api_channel, api_model):
        response = client.get("/api/v1/ai/models")
        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data) == 1
        assert data[0]["model_id"] == api_model.model_id

    def test_create_model(self, client, api_channel):
        response = client.post("/api/v1/ai/models", json={
            "channel_id": api_channel.id,
            "model_id": "custom-model",
            "display_name": "Custom Model",
        })
        assert response.status_code == 200
        assert response.json()["model_id"] == "custom-model"

    def test_set_default_model(self, client, api_channel, api_model):
        m2 = AiModel(
            channel_id=api_channel.id,
            model_id="m2",
            display_name="M2",
            is_active=True,
        )
        # 通过 API 创建第二个模型
        response = client.post("/api/v1/ai/models", json={
            "channel_id": api_channel.id,
            "model_id": "m2",
            "display_name": "M2",
        })
        m2_id = response.json()["id"]

        response = client.put(f"/api/v1/ai/models/{m2_id}/default")
        assert response.status_code == 200
        assert response.json()["is_default"] is True

    def test_toggle_model(self, client, api_model):
        response = client.put(f"/api/v1/ai/models/{api_model.id}/toggle?is_active=false")
        assert response.status_code == 200
        assert response.json()["is_active"] is False


class TestAIAnalysisAPI:
    @patch("app.api.v1.ai_analysis.MarketOverviewService")
    def test_market_overview_post_and_get(self, mock_service_cls, client, db_session):
        mock_service = MagicMock()
        mock_service.return_value.generate.return_value = {
            "success": True,
            "content": {"trade_date": "2026-08-02", "overview": "ok"},
        }
        mock_service_cls.return_value = mock_service.return_value
        mock_service_cls.side_effect = lambda **kwargs: mock_service.return_value

        response = client.post("/api/v1/ai/analysis/market-overview", json={})
        assert response.status_code == 200
        assert response.json()["overview"] == "ok"

        db_session.add(AiAnalysis(
            analysis_type="market_overview",
            target="market",
            analysis_date=date.today(),
            model_id="gpt-api",
            channel_name="APIChannel",
            content={"trade_date": "2026-08-02", "overview": "ok"},
        ))
        db_session.commit()

        today = date.today().isoformat()
        response = client.get(f"/api/v1/ai/analysis/market-overview?analysis_date={today}")
        assert response.status_code == 200
        assert response.json()["overview"] == "ok"

    @patch("app.api.v1.ai_analysis.StockAnalysisService")
    def test_stock_analysis_post_and_get(self, mock_service_cls, client, db_session, api_model):
        mock_service = MagicMock()
        mock_service.return_value.analyze.return_value = {
            "success": True,
            "content": {"ts_code": "000001.SZ", "score": 86},
        }
        mock_service_cls.side_effect = lambda **kwargs: mock_service.return_value

        response = client.post("/api/v1/ai/analysis/stock/000001.SZ", json={})
        assert response.status_code == 200
        assert response.json()["score"] == 86

        db_session.add(AiAnalysis(
            analysis_type="stock_analysis",
            target="000001.SZ",
            analysis_date=date.today(),
            model_id="gpt-api",
            channel_name="APIChannel",
            content={"ts_code": "000001.SZ", "score": 86},
        ))
        db_session.commit()

        response = client.get("/api/v1/ai/analysis/stock/000001.SZ")
        assert response.status_code == 200
        assert response.json()["ts_code"] == "000001.SZ"
        assert len(response.json()["data"]) == 1

    @patch("app.api.v1.ai_analysis.PortfolioDiagnosisService")
    def test_portfolio_diagnosis(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.return_value.diagnose.return_value = {
            "success": True,
            "content": {"summary": {"total_value": 50000}},
        }
        mock_service_cls.side_effect = lambda **kwargs: mock_service.return_value

        response = client.post("/api/v1/ai/analysis/portfolio-diagnosis", json={
            "positions": [
                {"ts_code": "000001.SZ", "name": "平安银行", "cost": 10.5, "volume": 1000},
            ]
        })
        assert response.status_code == 200
        assert response.json()["summary"]["total_value"] == 50000

    @patch("app.api.v1.ai_analysis.StockRecommendationService")
    def test_recommend_post_and_get(self, mock_service_cls, client, db_session):
        mock_service = MagicMock()
        mock_service.return_value.recommend.return_value = {
            "success": True,
            "content": {"recommend_date": "2026-08-02", "count": 1, "stocks": []},
        }
        mock_service_cls.side_effect = lambda **kwargs: mock_service.return_value

        response = client.post("/api/v1/ai/analysis/recommend", json={"top_n": 5})
        assert response.status_code == 200
        assert response.json()["count"] == 1

        db_session.add(AiAnalysis(
            analysis_type="stock_recommendation",
            target="market",
            analysis_date=date.today(),
            model_id="gpt-api",
            channel_name="APIChannel",
            content={"recommend_date": "2026-08-02", "count": 1, "stocks": []},
        ))
        db_session.commit()

        today = date.today().isoformat()
        response = client.get(f"/api/v1/ai/analysis/recommend?analysis_date={today}")
        assert response.status_code == 200
        assert response.json()["count"] == 1

    @patch("app.api.v1.ai_analysis.RiskWarningService")
    def test_risk_warning_post_and_get(self, mock_service_cls, client, db_session):
        mock_service = MagicMock()
        mock_service.return_value.analyze.return_value = {
            "success": True,
            "content": {"warning_date": "2026-08-02", "total": 0},
        }
        mock_service_cls.side_effect = lambda **kwargs: mock_service.return_value

        response = client.post("/api/v1/ai/analysis/risk-warning", json={})
        assert response.status_code == 200
        assert response.json()["total"] == 0

        db_session.add(AiAnalysis(
            analysis_type="risk_warning",
            target="market",
            analysis_date=date.today(),
            model_id="gpt-api",
            channel_name="APIChannel",
            content={"warning_date": "2026-08-02", "total": 0},
        ))
        db_session.commit()

        today = date.today().isoformat()
        response = client.get(f"/api/v1/ai/analysis/risk-warning?analysis_date={today}")
        assert response.status_code == 200
        assert response.json()["total"] == 0
