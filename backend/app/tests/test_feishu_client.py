
from unittest.mock import patch, MagicMock
import pytest
from app.services.notification.feishu_client import FeishuClient
from app.models.notification import Notification


@pytest.fixture
def client(db_session):
    return FeishuClient(
        webhook_url="https://open.feishu.cn/open-apis/bot/v2/hook/test",
        enabled=True,
        retry_count=1,
    )


class TestFeishuClient:
    def test_send_text_success(self, client, db_session):
        with patch("requests.post") as mock_post:
            mock_post.return_value.status_code = 200
            result = client.send_text("测试消息", ntype="manual")

        assert result["success"] is True
        assert result["status_code"] == 200

        saved = db_session.query(Notification).filter(Notification.type == "manual").first()
        assert saved is not None
        assert saved.status == "sent"
        assert saved.content == "测试消息"

    def test_send_text_failure_records_failed(self, client, db_session):
        with patch("requests.post") as mock_post:
            mock_post.side_effect = Exception("network error")
            result = client.send_text("测试失败", ntype="manual")

        assert result["success"] is False
        saved = db_session.query(Notification).filter(Notification.type == "manual").first()
        assert saved is not None
        assert saved.status == "failed"

    def test_send_card_success(self, client, db_session):
        with patch("requests.post") as mock_post:
            mock_post.return_value.status_code = 200
            result = client.send_card(
                title="测试卡片",
                elements=[{"tag": "div", "text": {"tag": "lark_md", "content": "内容"}}],
                ntype="market_overview",
                template="blue",
            )

        assert result["success"] is True
        saved = db_session.query(Notification).filter(Notification.type == "market_overview").first()
        assert saved is not None
        assert saved.status == "sent"
        assert saved.title == "测试卡片"

    def test_send_message_disabled(self, db_session):
        disabled_client = FeishuClient(
            webhook_url="https://open.feishu.cn/open-apis/bot/v2/hook/test",
            enabled=False,
        )
        result = disabled_client.send_message("标题", "内容")
        assert result["success"] is True
        assert result["status_code"] == 0

    def test_send_message_no_webhook(self, db_session):
        no_hook_client = FeishuClient(webhook_url="", enabled=True)
        result = no_hook_client.send_message("标题", "内容")
        assert result["success"] is False
        assert "Webhook" in result["error"]
