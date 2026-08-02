
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.ai_model import AiModelCreate
from app.services.ai.model_manager import ModelManager

router = APIRouter(prefix="/api/v1/ai/models", tags=["ai-models"])


def _manager(db: Session = Depends(get_db)) -> ModelManager:
    return ModelManager(db=db)


@router.get("")
async def list_models(
    channel_id: Optional[int] = Query(None),
    active_only: bool = Query(False),
    manager: ModelManager = Depends(_manager)
):
    return {"data": manager.list_models(channel_id=channel_id, active_only=active_only)}


@router.post("")
async def create_model(data: AiModelCreate, manager: ModelManager = Depends(_manager)):
    result = manager.add_model_manual(
        channel_id=data.channel_id,
        model_id=data.model_id,
        display_name=data.display_name,
        provider=data.provider,
        capabilities=data.capabilities,
        max_tokens=data.max_tokens,
    )
    if not result:
        raise HTTPException(status_code=400, detail="渠道不存在或模型已存在")
    return result


@router.put("/{model_id}/default")
async def set_default_model(model_id: int, manager: ModelManager = Depends(_manager)):
    result = manager.set_default_model(model_id)
    if not result:
        raise HTTPException(status_code=404, detail="模型不存在")
    return result


@router.put("/{model_id}/toggle")
async def toggle_model(model_id: int, is_active: bool, manager: ModelManager = Depends(_manager)):
    result = manager.toggle_model(model_id, is_active)
    if not result:
        raise HTTPException(status_code=404, detail="模型不存在")
    return result
