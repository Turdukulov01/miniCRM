# app/schemas.py
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# -------- Operator --------

class OperatorBase(BaseModel):
    name: str
    is_active: bool = True
    load_limit: int = 10


class OperatorCreate(OperatorBase):
    pass


class OperatorUpdate(BaseModel):
    is_active: Optional[bool] = None
    load_limit: Optional[int] = None


class OperatorOut(OperatorBase):
    id: int

    class Config:
        orm_mode = True


# -------- Source --------

class SourceBase(BaseModel):
    name: str


class SourceCreate(SourceBase):
    pass


class SourceOut(SourceBase):
    id: int

    class Config:
        orm_mode = True


# -------- OperatorSource (binding) --------

class OperatorSourceBindingCreate(BaseModel):
    operator_id: int
    weight: int = Field(..., gt=0)
    is_active: bool = True


class OperatorSourceBindingOut(BaseModel):
    id: int
    operator_id: int
    source_id: int
    weight: int
    is_active: bool

    class Config:
        orm_mode = True


# -------- Contact --------

class ContactCreate(BaseModel):
    """
    Запрос на регистрацию обращения.
    """
    lead_external_id: str
    lead_name: Optional[str] = None
    source_id: int
    payload: Optional[str] = None  # для будущих расширений


class ContactOut(BaseModel):
    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int]
    status: str
    created_at: datetime

    class Config:
        orm_mode = True


# -------- Lead --------

class LeadBase(BaseModel):
    external_id: str
    name: Optional[str] = None


class LeadCreate(LeadBase):
    pass


class LeadOut(LeadBase):
    id: int

    class Config:
        orm_mode = True


class LeadWithContactsOut(BaseModel):
    id: int
    external_id: str
    name: Optional[str]
    contacts: List[ContactOut]

    class Config:
        orm_mode = True


# -------- Stats --------

class OperatorStatsOut(BaseModel):
    operator_id: int
    operator_name: str
    total_contacts: int
    open_contacts: int
