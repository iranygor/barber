from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base


class ReminderTracking(Base):
    """Rastreia lembretes enviados para agendamentos do Supabase (por UUID)."""

    __tablename__ = "reminder_tracking"

    id = Column(Integer, primary_key=True)
    appointment_uuid = Column(String(36), unique=True, nullable=False, index=True)
    reminder_24h_sent = Column(Boolean, default=False)
    reminder_1h_sent = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
