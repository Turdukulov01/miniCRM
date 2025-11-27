# app/routers/operators.py
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Contact, Operator
from ..schemas import (
    OperatorCreate,
    OperatorOut,
    OperatorStatsOut,
    OperatorUpdate,
)

router = APIRouter(
    prefix="/operators",
    tags=["operators"],
)


@router.post("", response_model=OperatorOut)
def create_operator(
    operator_in: OperatorCreate,
    db: Session = Depends(get_db),
):
    op = Operator(
        name=operator_in.name,
        is_active=operator_in.is_active,
        load_limit=operator_in.load_limit,
    )
    db.add(op)
    db.commit()
    db.refresh(op)
    return op


@router.get("", response_model=List[OperatorOut])
def list_operators(db: Session = Depends(get_db)):
    operators = db.query(Operator).all()
    return operators


@router.patch("/{operator_id}", response_model=OperatorOut)
def update_operator(
    operator_id: int,
    operator_update: OperatorUpdate,
    db: Session = Depends(get_db),
):
    op = db.query(Operator).filter(Operator.id == operator_id).first()
    if not op:
        raise HTTPException(status_code=404, detail="Operator not found")

    if operator_update.is_active is not None:
        op.is_active = operator_update.is_active
    if operator_update.load_limit is not None:
        op.load_limit = operator_update.load_limit

    db.add(op)
    db.commit()
    db.refresh(op)
    return op


@router.get("/stats", response_model=List[OperatorStatsOut])
def operators_stats(db: Session = Depends(get_db)):
    """
    Простая витрина по операторам:
    - всего обращений;
    - открытых обращений.
    """
    operators = db.query(Operator).all()
    stats: List[OperatorStatsOut] = []
    for op in operators:
        total = db.query(Contact).filter(Contact.operator_id == op.id).count()
        open_cnt = (
            db.query(Contact)
            .filter(Contact.operator_id == op.id, Contact.status == "open")
            .count()
        )
        stats.append(
            OperatorStatsOut(
                operator_id=op.id,
                operator_name=op.name,
                total_contacts=total,
                open_contacts=open_cnt,
            )
        )
    return stats
