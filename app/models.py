# app/models.py
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from .db import Base


class Operator(Base):
    __tablename__ = "operators"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)
    load_limit = Column(Integer, nullable=False, default=10)

    source_settings = relationship(
        "OperatorSource",
        back_populates="operator",
        cascade="all, delete-orphan",
    )
    contacts = relationship("Contact", back_populates="operator")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=True)

    contacts = relationship("Contact", back_populates="lead")


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)

    operator_settings = relationship(
        "OperatorSource",
        back_populates="source",
        cascade="all, delete-orphan",
    )
    contacts = relationship("Contact", back_populates="source")


class OperatorSource(Base):
    """
    Настройки распределения оператора по конкретному источнику.
    """
    __tablename__ = "operator_sources"

    id = Column(Integer, primary_key=True, index=True)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    weight = Column(Integer, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    operator = relationship("Operator", back_populates="source_settings")
    source = relationship("Source", back_populates="operator_settings")


class Contact(Base):
    """
    Обращение лида из конкретного источника.
    Нагрузка считается по количеству Contact со статусом 'open'.
    """
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=True)

    status = Column(String, nullable=False, default="open")  # open / closed
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    lead = relationship("Lead", back_populates="contacts")
    source = relationship("Source", back_populates="contacts")
    operator = relationship("Operator", back_populates="contacts")
