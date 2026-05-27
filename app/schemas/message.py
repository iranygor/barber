from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.models.message_log import MessageType, MessageStatus


class SendMessageRequest(BaseModel):
    customer_id: int
    content: str
    message_type: MessageType = MessageType.manual


class BroadcastRequest(BaseModel):
    """Envio em massa para múltiplos clientes."""
    customer_ids: list[int]
    content: str


class MessageLogResponse(BaseModel):
    id: int
    customer_id: int
    appointment_id: Optional[int]
    message_type: MessageType
    phone: str
    content: str
    status: MessageStatus
    error_message: Optional[str]
    sent_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class SendMessageResponse(BaseModel):
    success: bool
    message: str
    log_id: Optional[int] = None
