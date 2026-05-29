from pydantic import BaseModel, model_validator
from datetime import datetime
from typing import Optional
from app.models.message_log import MessageType, MessageStatus


class SendMessageRequest(BaseModel):
    # Modo standalone: ID inteiro do cliente SQLite local
    customer_id: Optional[int] = None
    # Modo integrado: UUID do cliente no Supabase
    supabase_client_id: Optional[str] = None
    content: str
    message_type: MessageType = MessageType.manual

    @model_validator(mode="after")
    def require_one_id(self) -> "SendMessageRequest":
        if not self.customer_id and not self.supabase_client_id:
            raise ValueError("Informe customer_id (modo standalone) ou supabase_client_id (modo Supabase).")
        return self


class BroadcastRequest(BaseModel):
    """Envio em massa — use customer_ids (standalone) ou supabase_client_ids (Supabase)."""
    customer_ids: Optional[list[int]] = None
    supabase_client_ids: Optional[list[str]] = None
    content: str

    @model_validator(mode="after")
    def require_one_list(self) -> "BroadcastRequest":
        if not self.customer_ids and not self.supabase_client_ids:
            raise ValueError("Informe customer_ids ou supabase_client_ids.")
        return self


class MessageLogResponse(BaseModel):
    id: int
    customer_id: Optional[int]
    appointment_id: Optional[int]
    supabase_client_id: Optional[str] = None
    supabase_appointment_id: Optional[str] = None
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
