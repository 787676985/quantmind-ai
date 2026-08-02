
from datetime import date
from unittest.mock import patch
import pytest

from app.models.notification import Notification


class TestNotificationAPI:
    def test_status(self, client):
        response = client.get("/api/v1/notification/status")
        assert response.status_code == 200
        data = response.json()
        assert "enabled" in data
        assert "webhook_configured" in data

    def test_send_manual(self, client, db_session):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_manual.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/send", json={
                "title": "测试标题",
                "content": "测试内容",
            })

        assert response.status_code == 200
        mock_service.send_manual.assert_called_once_with("测试标题", "测试内容")

    def test_trigger_market_overview(self, client, db_session):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_market_overview.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/trigger/market-overview", json={"date": "2026-08-02"})

        assert response.status_code == 200
        mock_service.send_market_overview.assert_called_once_with(date_str="2026-08-02")

    def test_trigger_stock_recommendation(self, client):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_stock_recommendation.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/trigger/stock-recommendation", json={})

        assert response.status_code == 200

    def test_trigger_risk_warning(self, client):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_risk_warning.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/trigger/risk-warning", json={})

        assert response.status_code == 200

    def test_trigger_daily_summary(self, client):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_daily_summary.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/trigger/daily-summary", json={})

        assert response.status_code == 200

    def test_trigger_strategy_report(self, client):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_strategy_report.return_value = {"success": True, "status_code": 200}

            response = client.post("/api/v1/notification/trigger/strategy-report", json={})

        assert response.status_code == 200

    def test_trigger_all(self, client):
        with patch("app.api.v1.notification.NotificationService") as mock_service_cls:
            mock_service = mock_service_cls.return_value
            mock_service.send_all.return_value = {"success": True, "data": {}}

            response = client.post("/api/v1/notification/trigger/all", json={})

        assert response.status_code == 200

    def test_history(self, client, db_session):
        db_session.add(Notification(
            type="manual",
            title="历史通知",
            content="内容",
            status="sent",
            webhook_url="https://example.com",
        ))
        db_session.commit()

        response = client.get("/api/v1/notification/history")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["data"]) == 1

    def test_history_with_filter(self, client, db_session):
        db_session.add(Notification(
            type="manual",
            title="历史通知",
            content="内容",
            status="sent",
        ))
        db_session.add(Notification(
            type="market_overview",
            title="市场总览",
            content="内容",
            status="failed",
        ))
        db_session.commit()

        response = client.get("/api/v1/notification/history?type=manual&status=sent")
        data = response.json()
        assert data["total"] == 1
        assert data["data"][0]["type"] == "manual"
