
from unittest.mock import MagicMock
import pytest
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel
from app.services.ai.channel_manager import ChannelManager
from app.services.ai.model_manager import ModelManager


@pytest.fixture
def channel_manager(db_session):
    return ChannelManager(db=db_session)


@pytest.fixture
def model_manager(db_session):
    return ModelManager(db=db_session)


class TestChannelManager:
    def test_create_channel(self, channel_manager):
        data = {
            "name": "TestChannel",
            "protocol": "openai_compatible",
            "base_url": "https://example.com/v1",
            "api_key": "sk-test-key-12345",
        }
        result = channel_manager.create_channel(data)
        assert result["name"] == "TestChannel"
        assert result["protocol"] == "openai_compatible"
        assert "***" in result["api_key"]
        assert "test-key" not in result["api_key"]

    def test_list_and_get_channel(self, channel_manager):
        channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        channel_manager.create_channel({
            "name": "C2",
            "base_url": "https://c2.com/v1",
            "api_key": "k2",
            "is_active": False,
        })

        all_channels = channel_manager.list_channels()
        assert len(all_channels) == 2

        active_channels = channel_manager.list_channels(active_only=True)
        assert len(active_channels) == 1
        assert active_channels[0]["name"] == "C1"

        c1 = channel_manager.get_channel(all_channels[0]["id"])
        assert c1["name"] == "C1"

    def test_update_channel(self, channel_manager):
        created = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "old-key",
        })
        result = channel_manager.update_channel(created["id"], {
            "name": "C1-Updated",
            "api_key": "new-key-longer",
        })
        assert result["name"] == "C1-Updated"
        assert result["api_key"].startswith("new-")
        assert "***" in result["api_key"]

    def test_delete_channel_cascade(self, channel_manager, model_manager):
        created = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        model_manager.add_model_manual(created["id"], "m1", "Model 1")

        assert channel_manager.delete_channel(created["id"]) is True
        assert channel_manager.get_channel(created["id"]) is None
        assert model_manager.list_models(channel_id=created["id"]) == []

    def test_test_channel_missing_key(self, channel_manager):
        created = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "",
        })
        result = channel_manager.test_channel(created["id"])
        assert result["success"] is False
        assert "API Key" in result["message"]

    def test_test_channel_success(self, channel_manager):
        created = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "sk-test",
        })

        mock_client = MagicMock()
        mock_client.return_value.test_connection.return_value = {
            "success": True,
            "message": "ok",
            "models_found": 3,
        }

        result = channel_manager.test_channel(created["id"], ai_client_cls=mock_client)
        assert result["success"] is True
        assert result["models_found"] == 3


class TestModelManager:
    def test_add_model_manual(self, channel_manager, model_manager):
        channel = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        result = model_manager.add_model_manual(channel["id"], "gpt-5", "GPT-5")
        assert result["model_id"] == "gpt-5"
        assert result["display_name"] == "GPT-5"
        assert result["is_active"] is True

    def test_add_duplicate_model_returns_existing(self, channel_manager, model_manager):
        channel = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        model_manager.add_model_manual(channel["id"], "gpt-5", "GPT-5")
        result = model_manager.add_model_manual(channel["id"], "gpt-5", "GPT-5-New")
        assert result["display_name"] == "GPT-5"

    def test_set_default_model(self, channel_manager, model_manager):
        channel = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        m1 = model_manager.add_model_manual(channel["id"], "m1", "M1")
        m2 = model_manager.add_model_manual(channel["id"], "m2", "M2")

        model_manager.set_default_model(m2["id"])
        default_model = model_manager.get_default_model()
        assert default_model["id"] == m2["id"]
        assert default_model["is_default"] is True

        updated_m1 = model_manager.get_model(m1["id"])
        assert updated_m1["is_default"] is False

    def test_toggle_model(self, channel_manager, model_manager):
        channel = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })
        m1 = model_manager.add_model_manual(channel["id"], "m1", "M1")
        result = model_manager.toggle_model(m1["id"], False)
        assert result["is_active"] is False

    def test_discover_models(self, channel_manager, model_manager):
        channel = channel_manager.create_channel({
            "name": "C1",
            "base_url": "https://c1.com/v1",
            "api_key": "k1",
        })

        mock_client = MagicMock()
        mock_client.return_value.discover_models.return_value = {
            "success": True,
            "models": [
                {"id": "m1", "display_name": "M1", "provider": "openai"},
                {"id": "m2", "display_name": "M2", "provider": "deepseek"},
            ],
        }

        result = model_manager.discover_models(channel["id"], ai_client_cls=mock_client)
        assert result["success"] is True
        assert result["models_found"] == 2
        assert result["models_added"] == 2

        models = model_manager.list_models(channel_id=channel["id"])
        assert len(models) == 2

        # 再次发现应更新而非重复新增
        result2 = model_manager.discover_models(channel["id"], ai_client_cls=mock_client)
        assert result2["models_updated"] == 2
        assert result2["models_added"] == 0
