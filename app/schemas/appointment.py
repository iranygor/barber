from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.models.appointment import AppointmentStatus


class AppointmentBase(BaseModel):
    service: str
    scheduled_at: datetime
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    customer_id: int


class AppointmentUpdate(BaseModel):
    service: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = None


class AppointmentResponse(AppointmentBase):
    id: int
    customer_id: int
    status: AppointmentStatus
    reminder_24h_sent: bool
    reminder_1h_sent: bool
    created_at: datetime

    model_config = {"from_attributes": True}
