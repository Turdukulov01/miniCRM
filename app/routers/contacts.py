# app/routers/contacts.py
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Contact
from ..schemas import ContactCreate, ContactOut
from ..services.distribution import create_contact_with_distribution

router = APIRouter(
    prefix="/contacts",
    tags=["contacts"],
)


@router.post("", response_model=ContactOut)
def create_contact(
    contact_in: ContactCreate,
    db: Session = Depends(get_db),
):
    """
    Точка входа для нового обращения:
    - идентификация лида по external_id;
    - выбор оператора по весам и лимитам;
    - создание Contact.
    """
    try:
        contact = create_contact_with_distribution(db, contact_in)
    except ValueError as e:
        # сейчас только кейс Source not found
        raise HTTPException(status_code=404, detail=str(e))
    return contact


@router.post("/{contact_id}/close", response_model=ContactOut)
def close_contact(
    contact_id: int,
    db: Session = Depends(get_db),
):
    """
    Закрытие обращения -> нагрузка оператора уменьшается.
    """
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.status = "closed"
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.get("", response_model=List[ContactOut])
def list_contacts(db: Session = Depends(get_db)):
    """
    Простой список обращений — для ручной проверки распределения.
    """
    contacts = db.query(Contact).all()
    return contacts
