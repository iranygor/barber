from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


class MessageType(str, enum.Enum):
    reminder_24h = "reminder_24h"
    reminder_1h = "reminder_1h"
    confirmation = "confirmation"
    cancellation = "cancellation"
    promotional = "promotional"
    birthday = "birthday"
    manual = "manual"


class MessageStatus(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    failed = "failed"


class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(Integer, primary_key=True, index=True)
    # Modo standalone (SQLite local)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    # Modo integrado (Supabase) — UUIDs do painel Barbeiro
    supabase_client_id = Column(String(36), nullable=True, index=True)
    supabase_appointment_id = Column(String(36), nullable=True, index=True)
    # Campos comuns
    message_type = Column(Enum(MessageType), nullable=False)
    phone = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(Enum(MessageStatus), default=MessageStatus.pending)
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer", back_populates="message_logs")
    appointment = relationship("Appointment", back_populates="message_logs")
