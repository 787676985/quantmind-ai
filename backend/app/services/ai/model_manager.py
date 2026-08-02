
import time
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel


def _model_to_dict(model: AiModel) -> Dict[str, Any]:
    return {
        "id": model.id,
        "channel_id": model.channel_id,
        "channel_name": model.channel.name if model.channel else None,
        "model_id": model.model_id,
        "display_name": model.display_name,
        "provider": model.provider,
        "capabilities": model.capabilities,
        "max_tokens": model.max_tokens,
        "is_active": model.is_active,
        "is_default": model.is_default,
        "created_at": model.created_at.isoformat() if model.created_at else None,
        "updated_at": model.updated_at.isoformat() if model.updated_at else None,
    }


class ModelManager:
    def __init__(self, db: Session):
        self.db = db

    def list_models(self, channel_id: Optional[int] = None, active_only: bool = False) -> List[Dict[str, Any]]:
        query = self.db.query(AiModel)
        if channel_id:
            query = query.filter(AiModel.channel_id == channel_id)
        if active_only:
            query = query.filter(AiModel.is_active == True)
        return [_model_to_dict(m) for m in query.all()]

    def get_model(self, model_id: int) -> Optional[Dict[str, Any]]:
        model = self.db.query(AiModel).filter(AiModel.id == model_id).first()
        return _model_to_dict(model) if model else None

    def get_model_raw(self, model_id: int) -> Optional[AiModel]:
        return self.db.query(AiModel).filter(AiModel.id == model_id).first()

    def get_default_model(self) -> Optional[Dict[str, Any]]:
        model = self.db.query(AiModel).filter(AiModel.is_default == True, AiModel.is_active == True).first()
        if not model:
            model = self.db.query(AiModel).filter(AiModel.is_active == True).first()
        return _model_to_dict(model) if model else None

    def get_default_model_raw(self) -> Optional[AiModel]:
        model = self.db.query(AiModel).filter(AiModel.is_default == True, AiModel.is_active == True).first()
        if not model:
            model = self.db.query(AiModel).filter(AiModel.is_active == True).first()
        return model

    def find_model_by_model_id(self, model_id: str) -> Optional[AiModel]:
        return self.db.query(AiModel).filter(AiModel.model_id == model_id, AiModel.is_active == True).first()

    def set_default_model(self, model_id: int) -> Optional[Dict[str, Any]]:
        model = self.get_model_raw(model_id)
        if not model:
            return None

        self.db.query(AiModel).update({AiModel.is_default: False})
        model.is_default = True
        model.is_active = True
        self.db.commit()
        self.db.refresh(model)
        app_logger.info(f"Set default AI model: {model.model_id} (id={model.id})")
        return _model_to_dict(model)

    def add_model_manual(self, channel_id: int, model_id: str, display_name: str, **kwargs) -> Optional[Dict[str, Any]]:
        channel = self.db.query(AiChannel).filter(AiChannel.id == channel_id).first()
        if not channel:
            return None

        existing = self.db.query(AiModel).filter(
            AiModel.channel_id == channel_id,
            AiModel.model_id == model_id
        ).first()
        if existing:
            return _model_to_dict(existing)

        model = AiModel(
            channel_id=channel_id,
            model_id=model_id,
            display_name=display_name,
            provider=kwargs.get("provider"),
            capabilities=kwargs.get("capabilities", {}),
            max_tokens=kwargs.get("max_tokens", 4096),
            is_active=True,
            is_default=kwargs.get("is_default", False),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        app_logger.info(f"Added AI model: {model.model_id} (id={model.id})")
        return _model_to_dict(model)

    def toggle_model(self, model_id: int, is_active: bool) -> Optional[Dict[str, Any]]:
        model = self.get_model_raw(model_id)
        if not model:
            return None
        model.is_active = is_active
        self.db.commit()
        self.db.refresh(model)
        return _model_to_dict(model)

    def discover_models(self, channel_id: int, ai_client_cls=None) -> Dict[str, Any]:
        channel = self.db.query(AiChannel).filter(AiChannel.id == channel_id).first()
        if not channel:
            return {"success": False, "message": "渠道不存在"}

        try:
            if ai_client_cls is None:
                from app.services.ai.ai_client import AIClient
                ai_client_cls = AIClient

            client = ai_client_cls(db=self.db)
            start = time.time()
            result = client.discover_models(channel_id=channel.id)
            latency_ms = int((time.time() - start) * 1000)

            if not result.get("success"):
                return {**result, "latency_ms": latency_ms}

            discovered = result.get("models", [])
            added = 0
            updated = 0

            for item in discovered:
                mid = item.get("id") or item.get("model_id")
                if not mid:
                    continue

                existing = self.db.query(AiModel).filter(
                    AiModel.channel_id == channel_id,
                    AiModel.model_id == mid
                ).first()

                if existing:
                    existing.display_name = item.get("display_name") or existing.display_name
                    existing.provider = item.get("provider") or existing.provider
                    existing.capabilities = item.get("capabilities") or existing.capabilities
                    existing.max_tokens = item.get("max_tokens") or existing.max_tokens
                    updated += 1
                else:
                    model = AiModel(
                        channel_id=channel_id,
                        model_id=mid,
                        display_name=item.get("display_name") or mid,
                        provider=item.get("provider"),
                        capabilities=item.get("capabilities", {}),
                        max_tokens=item.get("max_tokens", 4096),
                        is_active=True,
                    )
                    self.db.add(model)
                    added += 1

            self.db.commit()
            app_logger.info(
                f"Discovered models for channel {channel.name}: added={added}, updated={updated}"
            )

            return {
                "success": True,
                "channel": channel.name,
                "models_found": len(discovered),
                "models_added": added,
                "models_updated": updated,
                "models": discovered,
                "latency_ms": latency_ms,
            }
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Discover models failed for channel {channel_id}: {e}")
            return {"success": False, "message": str(e)}
