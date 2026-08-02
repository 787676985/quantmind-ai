
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AiChannelBase(BaseModel):
    name: str = Field(..., max_length=50)
    protocol: str = Field(default="openai_compatible", max_length=30)
    base_url: str = Field(..., max_length=255)
    api_key: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    is_active: bool = True
    auto_discovery: bool = True


class AiChannelCreate(AiChannelBase):
    pass


class AiChannelUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=50)
    protocol: Optional[str] = Field(default=None, max_length=30)
    base_url: Optional[str] = Field(default=None, max_length=255)
    api_key: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    auto_discovery: Optional[bool] = None


class AiChannelResponse(BaseModel):
    id: int
    name: str
    protocol: str
    base_url: str
    api_key: str
    description: Optional[str] = None
    is_active: bool
    auto_discovery: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
