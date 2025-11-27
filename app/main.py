# app/main.py
from fastapi import FastAPI

from .db import Base, engine
from .routers import contacts, leads, operators, sources

# создаём таблицы один раз при старте приложения
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Mini CRM Lead Distribution")


app.include_router(operators.router)
app.include_router(sources.router)
app.include_router(contacts.router)
app.include_router(leads.router)
