
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class AiModelBase(BaseModel):
    channel_id: int
    model_id: str = Field(..., max_length=100)
    display_name: str = Field(..., max_length=100)
    provider: Optional[str] = Field(default=None, max_length=50)
    capabilities: Dict[str, Any] = Field(default_factory=dict)
    max_tokens: int = Field(default=4096, ge=1)
    is_active: bool = True
    is_default: bool = False


class AiModelCreate(AiModelBase):
    pass


class AiModelUpdate(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=100)
    provider: Optional[str] = Field(default=None, max_length=50)
    capabilities: Optional[Dict[str, Any]] = None
    max_tokens: Optional[int] = Field(default=None, ge=1)
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class AiModelResponse(BaseModel):
    id: int
    channel_id: int
    channel_name: Optional[str] = None
    model_id: str
    display_name: str
    provider: Optional[str] = None
    capabilities: Dict[str, Any]
    max_tokens: int
    is_active: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
