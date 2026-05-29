"""
Serviço de lembretes integrado com o Supabase do painel Barbeiro.

Lê clientes e agendamentos do Supabase (tabelas: clients, appointments, services),
rastreia lembretes enviados em SQLite local (tabela: reminder_tracking),
e registra logs em SQLite local (tabela: message_logs).
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.reminder_tracking import ReminderTracking
from app.models.message_log import MessageLog, MessageType, MessageStatus
from app.services.whatsapp import WhatsAppService, EvolutionAPIError
from app.supabase_client import get_supabase

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_reminder_message(client_name: str, service_name: str, scheduled_at: datetime, hours_before: int) -> str:
    first_name = client_name.split()[0]
    scheduled_str = scheduled_at.strftime("%d/%m/%Y às %H:%M")

    if hours_before >= 24:
        intro = f"Olá, *{first_name}*! 👋"
        timing = "amanhã"
    else:
        intro = f"Oi, *{first_name}*! ⏰"
        timing = f"em {hours_before} hora(s)"

    return (
        f"{intro}\n\n"
        f"Passando para lembrar que você tem um agendamento *{timing}*:\n\n"
        f"✂️ *Serviço:* {service_name}\n"
        f"📅 *Data/Hora:* {scheduled_str}\n\n"
        f"Qualquer dúvida, é só chamar! 😊"
    )


def _get_or_create_tracking(db: Session, appointment_uuid: str) -> ReminderTracking:
    tracking = db.query(ReminderTracking).filter_by(appointment_uuid=appointment_uuid).first()
    if not tracking:
        tracking = ReminderTracking(appointment_uuid=appointment_uuid)
        db.add(tracking)
        db.flush()
    return tracking


async def _send_reminder(
    db: Session,
    whatsapp: WhatsAppService,
    appointment_uuid: str,
    client_uuid: str,
    client_name: str,
    client_phone: str,
    service_name: str,
    scheduled_at: datetime,
    hours_before: int,
    message_type: MessageType,
    tracking: ReminderTracking,
) -> bool:
    content = _build_reminder_message(client_name, service_name, scheduled_at, hours_before)

    log = MessageLog(
        supabase_client_id=client_uuid,
        supabase_appointment_id=appointment_uuid,
        message_type=message_type,
        phone=client_phone,
        content=content,
        status=MessageStatus.pending,
    )
    db.add(log)
    db.flush()

    try:
        await whatsapp.send_text(client_phone, content)
        log.status = MessageStatus.sent
        log.sent_at = datetime.now(timezone.utc)

        if message_type == MessageType.reminder_24h:
            tracking.reminder_24h_sent = True
        elif message_type == MessageType.reminder_1h:
            tracking.reminder_1h_sent = True

        db.commit()
        logger.info(f"Lembrete {message_type} enviado para {client_name} (agendamento {appointment_uuid})")
        return True

    except EvolutionAPIError as e:
        log.status = MessageStatus.failed
        log.error_message = str(e)
        db.commit()
        logger.error(f"Falha ao enviar lembrete para {client_phone}: {e}")
        return False


async def process_reminders_supabase(db: Session) -> dict:
    """
    Job principal (modo Supabase): busca agendamentos do painel Barbeiro
    e envia lembretes via WhatsApp.
    """
    whatsapp = WhatsAppService()
    now = datetime.now(timezone.utc)
    stats = {"sent": 0, "failed": 0, "skipped": 0}

    supabase = get_supabase()

    # Monta query: appointments com clients e services relacionados
    query = (
        supabase.table("appointments")
        .select("id, scheduled_at, status, barber_id, clients!client_id(id, name, phone), services!service_id(name)")
        .in_("status", ["scheduled", "confirmed"])
        .gt("scheduled_at", now.isoformat())
    )

    if settings.supabase_barber_id:
        query = query.eq("barber_id", settings.supabase_barber_id)

    response = query.execute()

    if not response.data:
        logger.info("Nenhum agendamento futuro encontrado no Supabase.")
        return stats

    for row in response.data:
        appointment_uuid = row.get("id")
        scheduled_str = row.get("scheduled_at")
        client_data = row.get("clients") or {}
        service_data = row.get("services") or {}

        if not appointment_uuid or not scheduled_str or not client_data:
            stats["skipped"] += 1
            continue

        client_name = client_data.get("name", "Cliente")
        client_phone = client_data.get("phone", "")
        client_uuid = client_data.get("id", "")
        service_name = service_data.get("name", "Serviço")

        if not client_phone:
            logger.warning(f"Agendamento {appointment_uuid} sem telefone do cliente, pulando.")
            stats["skipped"] += 1
            continue

        # Parse scheduled_at (ISO 8601 string from Supabase)
        try:
            scheduled_at = datetime.fromisoformat(scheduled_str.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            logger.warning(f"Data inválida no agendamento {appointment_uuid}: {scheduled_str}")
            stats["skipped"] += 1
            continue

        minutes_until = (scheduled_at - now).total_seconds() / 60
        tracking = _get_or_create_tracking(db, appointment_uuid)

        sent = False

        # Lembrete de 24h
        if settings.reminder_hours_before > 0:
            target_h = settings.reminder_hours_before
            if (
                not tracking.reminder_24h_sent
                and target_h * 60 >= minutes_until > (target_h - 1) * 60
            ):
                success = await _send_reminder(
                    db, whatsapp, appointment_uuid, client_uuid,
                    client_name, client_phone, service_name, scheduled_at,
                    hours_before=target_h, message_type=MessageType.reminder_24h,
                    tracking=tracking,
                )
                stats["sent" if success else "failed"] += 1
                sent = True

        # Lembrete de 1h
        if not sent and settings.reminder_hours_before_2 > 0:
            target_h2 = settings.reminder_hours_before_2
            if (
                not tracking.reminder_1h_sent
                and target_h2 * 60 >= minutes_until > (target_h2 - 1) * 60
            ):
                success = await _send_reminder(
                    db, whatsapp, appointment_uuid, client_uuid,
                    client_name, client_phone, service_name, scheduled_at,
                    hours_before=target_h2, message_type=MessageType.reminder_1h,
                    tracking=tracking,
                )
                stats["sent" if success else "failed"] += 1
                sent = True

        if not sent:
            stats["skipped"] += 1

    logger.info(
        f"Rodada de lembretes (Supabase) concluída — "
        f"enviados: {stats['sent']}, falhas: {stats['failed']}, sem ação: {stats['skipped']}"
    )
    return stats
