
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.ai_channel import AiChannelCreate, AiChannelUpdate
from app.services.ai.channel_manager import ChannelManager
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/api/v1/ai/channels", tags=["ai-channels"])


def _manager(db: Session = Depends(get_db)) -> ChannelManager:
    return ChannelManager(db=db)


@router.get("")
async def list_channels(active_only: bool = False, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    return {"data": manager.list_channels(active_only=active_only)}


@router.post("")
async def create_channel(data: AiChannelCreate, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    return manager.create_channel(data.model_dump())


@router.get("/{channel_id}")
async def get_channel(channel_id: int, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    channel = manager.get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="渠道不存在")
    return channel


@router.put("/{channel_id}")
async def update_channel(channel_id: int, data: AiChannelUpdate, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    channel = manager.update_channel(channel_id, data.model_dump(exclude_unset=True))
    if not channel:
        raise HTTPException(status_code=404, detail="渠道不存在")
    return channel


@router.delete("/{channel_id}")
async def delete_channel(channel_id: int, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    if not manager.delete_channel(channel_id):
        raise HTTPException(status_code=404, detail="渠道不存在")
    return {"success": True}


@router.post("/{channel_id}/test")
async def test_channel(channel_id: int, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    return manager.test_channel(channel_id)


@router.post("/{channel_id}/discover")
async def discover_models(channel_id: int, manager: ChannelManager = Depends(_manager), user=Depends(get_current_user)):
    from app.services.ai.model_manager import ModelManager
    model_manager = ModelManager(db=manager.db)
    return model_manager.discover_models(channel_id)
