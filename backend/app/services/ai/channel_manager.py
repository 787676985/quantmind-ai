
import time
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel


def _mask_api_key(api_key: str) -> str:
    if not api_key or len(api_key) <= 8:
        return "***"
    return api_key[:4] + "***" + api_key[-4:]


def _channel_to_dict(channel: AiChannel, mask_key: bool = True) -> Dict[str, Any]:
    return {
        "id": channel.id,
        "name": channel.name,
        "protocol": channel.protocol,
        "base_url": channel.base_url,
        "api_key": _mask_api_key(channel.api_key) if mask_key else channel.api_key,
        "description": channel.description,
        "is_active": channel.is_active,
        "auto_discovery": channel.auto_discovery,
        "created_at": channel.created_at.isoformat() if channel.created_at else None,
        "updated_at": channel.updated_at.isoformat() if channel.updated_at else None,
    }


class ChannelManager:
    def __init__(self, db: Session):
        self.db = db

    def list_channels(self, active_only: bool = False) -> List[Dict[str, Any]]:
        query = self.db.query(AiChannel)
        if active_only:
            query = query.filter(AiChannel.is_active == True)
        return [_channel_to_dict(c) for c in query.all()]

    def get_channel(self, channel_id: int) -> Optional[Dict[str, Any]]:
        channel = self.db.query(AiChannel).filter(AiChannel.id == channel_id).first()
        return _channel_to_dict(channel) if channel else None

    def get_channel_raw(self, channel_id: int) -> Optional[AiChannel]:
        return self.db.query(AiChannel).filter(AiChannel.id == channel_id).first()

    def create_channel(self, data: Dict[str, Any]) -> Dict[str, Any]:
        channel = AiChannel(
            name=data["name"],
            protocol=data.get("protocol", "openai_compatible"),
            base_url=data["base_url"],
            api_key=data.get("api_key", ""),
            description=data.get("description"),
            is_active=data.get("is_active", True),
            auto_discovery=data.get("auto_discovery", True),
        )
        self.db.add(channel)
        self.db.commit()
        self.db.refresh(channel)
        app_logger.info(f"Created AI channel: {channel.name} (id={channel.id})")
        return _channel_to_dict(channel)

    def update_channel(self, channel_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        channel = self.get_channel_raw(channel_id)
        if not channel:
            return None

        for field in ["name", "protocol", "base_url", "description", "is_active", "auto_discovery"]:
            if field in data:
                setattr(channel, field, data[field])

        if "api_key" in data and data["api_key"]:
            masked = _mask_api_key(data["api_key"])
            if masked != data["api_key"]:
                channel.api_key = data["api_key"]

        self.db.commit()
        self.db.refresh(channel)
        app_logger.info(f"Updated AI channel: {channel.name} (id={channel.id})")
        return _channel_to_dict(channel)

    def delete_channel(self, channel_id: int) -> bool:
        channel = self.get_channel_raw(channel_id)
        if not channel:
            return False
        self.db.delete(channel)
        self.db.commit()
        app_logger.info(f"Deleted AI channel: {channel_id}")
        return True

    def test_channel(self, channel_id: int, ai_client_cls=None) -> Dict[str, Any]:
        channel = self.get_channel_raw(channel_id)
        if not channel:
            return {"success": False, "message": "渠道不存在", "models_found": 0, "latency_ms": 0}

        if not channel.api_key:
            return {"success": False, "message": "API Key 未配置", "models_found": 0, "latency_ms": 0}

        try:
            if ai_client_cls is None:
                from app.services.ai.ai_client import AIClient
                ai_client_cls = AIClient

            client = ai_client_cls(db=self.db)
            start = time.time()
            test_result = client.test_connection(channel_id=channel.id)
            latency_ms = int((time.time() - start) * 1000)

            return {
                "success": test_result.get("success", False),
                "message": test_result.get("message", ""),
                "models_found": test_result.get("models_found", 0),
                "latency_ms": latency_ms,
            }
        except Exception as e:
            app_logger.error(f"Test channel {channel_id} failed: {e}")
            return {"success": False, "message": str(e), "models_found": 0, "latency_ms": 0}
