from pydantic import BaseModel, field_validator
from datetime import date, datetime
from typing import Optional
import re


def normalize_phone(phone: str) -> str:
    """Remove tudo que não é número e garante formato internacional."""
    digits = re.sub(r"\D", "", phone)
    if not digits.startswith("55"):
        digits = "55" + digits
    return digits


class CustomerBase(BaseModel):
    name: str
    phone: str
    email: Optional[str] = None
    birthday: Optional[date] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_phone(v)


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    birthday: Optional[date] = None
    active: Optional[bool] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        return normalize_phone(v)


class CustomerResponse(CustomerBase):
    id: int
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
