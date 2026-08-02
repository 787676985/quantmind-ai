
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class NotificationTriggerRequest(BaseModel):
    date: Optional[str] = Field(default=None, description="YYYY-MM-DD")


class NotificationSendRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)


class NotificationHistoryResponse(BaseModel):
    id: int
    type: str
    title: str
    content: str
    status: str
    error_msg: Optional[str] = None
    webhook_url: Optional[str] = None
    sent_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationStatusResponse(BaseModel):
    enabled: bool
    webhook_configured: bool
    webhook_url: Optional[str] = None
