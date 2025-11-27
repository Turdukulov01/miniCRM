# app/routers/leads.py
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Lead
from ..schemas import LeadOut, LeadWithContactsOut

router = APIRouter(
    prefix="/leads",
    tags=["leads"],
)


@router.get("", response_model=List[LeadOut])
def list_leads(db: Session = Depends(get_db)):
    leads = db.query(Lead).all()
    return leads


@router.get("/{lead_id}", response_model=LeadWithContactsOut)
def get_lead_with_contacts(
    lead_id: int,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead
