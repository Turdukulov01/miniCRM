# app/routers/sources.py
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Operator, OperatorSource, Source
from ..schemas import (
    OperatorSourceBindingCreate,
    OperatorSourceBindingOut,
    SourceCreate,
    SourceOut,
)

router = APIRouter(
    prefix="/sources",
    tags=["sources"],
)


@router.post("", response_model=SourceOut)
def create_source(
    source_in: SourceCreate,
    db: Session = Depends(get_db),
):
    src = Source(name=source_in.name)
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.get("", response_model=List[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    sources = db.query(Source).all()
    return sources


@router.post(
    "/{source_id}/bindings",
    response_model=OperatorSourceBindingOut,
)
def bind_operator_to_source(
    source_id: int,
    binding_in: OperatorSourceBindingCreate,
    db: Session = Depends(get_db),
):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    operator = db.query(Operator).filter(Operator.id == binding_in.operator_id).first()
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")

    binding = OperatorSource(
        operator_id=operator.id,
        source_id=source.id,
        weight=binding_in.weight,
        is_active=binding_in.is_active,
    )
    db.add(binding)
    db.commit()
    db.refresh(binding)
    return binding


@router.get(
    "/{source_id}/bindings",
    response_model=List[OperatorSourceBindingOut],
)
def list_bindings_for_source(
    source_id: int,
    db: Session = Depends(get_db),
):
    bindings = (
        db.query(OperatorSource)
        .filter(OperatorSource.source_id == source_id)
        .all()
    )
    return bindings
