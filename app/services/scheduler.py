"""
Scheduler de tarefas periódicas usando APScheduler.
Roda a checagem de lembretes a cada 5 minutos.

Modo automático:
  - Se SUPABASE_URL e SUPABASE_KEY estiverem configurados, lê dados do painel Barbeiro.
  - Caso contrário, usa o banco SQLite local (modo standalone).
"""
import asyncio
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings
from app.database import SessionLocal

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def _run_reminder_job():
    """Wrapper síncrono para chamar o job assíncrono de lembretes."""
    settings = get_settings()
    db = SessionLocal()
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        if settings.supabase_enabled:
            from app.services.supabase_reminder import process_reminders_supabase
            stats = loop.run_until_complete(process_reminders_supabase(db))
        else:
            from app.services.reminder import process_reminders
            stats = loop.run_until_complete(process_reminders(db))

        logger.info(f"Job de lembretes finalizado: {stats}")
    except Exception as e:
        logger.exception(f"Erro no job de lembretes: {e}")
    finally:
        db.close()
        loop.close()


def start_scheduler():
    """Inicia o scheduler de lembretes."""
    scheduler.add_job(
        _run_reminder_job,
        trigger=IntervalTrigger(minutes=5),
        id="reminder_job",
        name="Envio automático de lembretes de agendamento",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler iniciado — verificando lembretes a cada 5 minutos.")


def stop_scheduler():
    """Para o scheduler ao desligar a aplicação."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler encerrado.")
