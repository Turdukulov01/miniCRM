# app/services/distribution.py
import random
from typing import Optional

from sqlalchemy.orm import Session

from ..models import (
    Contact,
    Lead,
    Operator,
    OperatorSource,
    Source,
)
from ..schemas import ContactCreate


def get_or_create_lead(
    db: Session,
    external_id: str,
    name: Optional[str],
) -> Lead:
    """
    Лид определяется по external_id.
    Если уже есть — переиспользуем, опционально обновляем name.
    """
    lead = db.query(Lead).filter(Lead.external_id == external_id).first()
    if lead:
        if name and not lead.name:
            lead.name = name
            db.add(lead)
            db.commit()
            db.refresh(lead)
        return lead

    lead = Lead(external_id=external_id, name=name)
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def get_operator_load(db: Session, operator_id: int) -> int:
    """
    Нагрузка: количество открытых обращений (status = 'open') у оператора.
    """
    return (
        db.query(Contact)
        .filter(Contact.operator_id == operator_id, Contact.status == "open")
        .count()
    )


def choose_operator_for_source(db: Session, source_id: int) -> Optional[Operator]:
    """
    Взвешенный выбор оператора для источника:
    - оператор активен;
    - есть активная настройка OperatorSource;
    - не превышен лимит нагрузки (open-обращения < load_limit);
    - выбор по весам (weight / сумма_весов).
    """
    bindings = (
        db.query(OperatorSource)
        .join(Operator, OperatorSource.operator_id == Operator.id)
        .filter(
            OperatorSource.source_id == source_id,
            OperatorSource.is_active == True,
            Operator.is_active == True,  # noqa
        )
        .all()
    )

    if not bindings:
        return None

    candidates = []
    for binding in bindings:
        load = get_operator_load(db, binding.operator_id)
        if load < binding.operator.load_limit:
            candidates.append((binding.operator, binding.weight))

    if not candidates:
        return None

    total_weight = sum(weight for _, weight in candidates)
    r = random.uniform(0, total_weight)
    acc = 0.0
    for operator, weight in candidates:
        acc += weight
        if r <= acc:
            return operator

    # fallback на всякий случай
    return candidates[-1][0]


def create_contact_with_distribution(
    db: Session,
    contact_in: ContactCreate,
) -> Contact:
    """
    Единая точка бизнес-логики:
    - найти/создать лида;
    - убедиться, что источник существует;
    - выбрать оператора по весам и лимитам;
    - создать Contact с operator_id или без него (если кандидатов нет).
    """
    lead = get_or_create_lead(
        db,
        external_id=contact_in.lead_external_id,
        name=contact_in.lead_name,
    )

    source = db.query(Source).filter(Source.id == contact_in.source_id).first()
    if not source:
        raise ValueError("Source not found")

    operator = choose_operator_for_source(db, source.id)

    contact = Contact(
        lead_id=lead.id,
        source_id=source.id,
        operator_id=operator.id if operator else None,
        status="open",
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact
