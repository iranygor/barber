from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import create_tables
from app.services.scheduler import start_scheduler, stop_scheduler
from app.routers import customers, appointments, messages

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_tables()
    start_scheduler()
    yield
    # Shutdown
    stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    description=(
        "Agente de mensagens WhatsApp para barbearia. "
        "Gerencia clientes, agendamentos e envia lembretes automáticos via Evolution API."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Routers
app.include_router(customers.router)
app.include_router(appointments.router)
app.include_router(messages.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.app_name,
        "status": "online",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
