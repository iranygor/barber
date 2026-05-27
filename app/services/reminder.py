"""
Serviço de lembretes: verifica agendamentos e envia lembretes via WhatsApp.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.appointment import Appointment, AppointmentStatus
from app.models.message_log import MessageLog, MessageType, MessageStatus
from app.services.whatsapp import WhatsAppService, EvolutionAPIError

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_reminder_message(appointment: Appointment, hours_before: int) -> str:
    """Monta a mensagem de lembrete personalizada."""
    customer_name = appointment.customer.name.split()[0]  # Primeiro nome
    scheduled_str = appointment.scheduled_at.strftime("%d/%m/%Y às %H:%M")

    if hours_before >= 24:
        intro = f"Olá, *{customer_name}*! 👋"
        timing = "amanhã"
    else:
        intro = f"Oi, *{customer_name}*! ⏰"
        timing = f"em {hours_before} hora(s)"

    return (
        f"{intro}\n\n"
        f"Passando para lembrar que você tem um agendamento *{timing}*:\n\n"
        f"✂️ *Serviço:* {appointment.service}\n"
        f"📅 *Data/Hora:* {scheduled_str}\n\n"
        f"Qualquer dúvida, é só chamar! 😊"
    )


async def send_reminder(
    db: Session,
    whatsapp: WhatsAppService,
    appointment: Appointment,
    hours_before: int,
    message_type: MessageType,
) -> bool:
    """
    Envia lembrete para um agendamento específico e registra no log.

    Returns:
        True se enviou com sucesso, False caso contrário.
    """
    content = _build_reminder_message(appointment, hours_before)
    phone = appointment.customer.phone

    log = MessageLog(
        customer_id=appointment.customer_id,
        appointment_id=appointment.id,
        message_type=message_type,
        phone=phone,
        content=content,
        status=MessageStatus.pending,
    )
    db.add(log)
    db.flush()

    try:
        await whatsapp.send_text(phone, content)
        log.status = MessageStatus.sent
        log.sent_at = datetime.now(timezone.utc)

        # Marca flag no agendamento para não reenviar
        if message_type == MessageType.reminder_24h:
            appointment.reminder_24h_sent = True
        elif message_type == MessageType.reminder_1h:
            appointment.reminder_1h_sent = True

        db.commit()
        logger.info(
            f"Lembrete {message_type} enviado para {appointment.customer.name} "
            f"(agendamento #{appointment.id})"
        )
        return True

    except EvolutionAPIError as e:
        log.status = MessageStatus.failed
        log.error_message = str(e)
        db.commit()
        logger.error(f"Falha ao enviar lembrete para {phone}: {e}")
        return False


async def process_reminders(db: Session) -> dict:
    """
    Job principal: verifica todos os agendamentos pendentes e envia lembretes.
    Deve ser chamado periodicamente pelo scheduler.

    Returns:
        Resumo com contadores de sucessos e falhas.
    """
    whatsapp = WhatsAppService()
    now = datetime.now(timezone.utc)
    stats = {"sent": 0, "failed": 0, "skipped": 0}

    # Busca agendamentos futuros com status scheduled ou confirmed
    upcoming = (
        db.query(Appointment)
        .filter(
            Appointment.status.in_([AppointmentStatus.scheduled, AppointmentStatus.confirmed]),
            Appointment.scheduled_at > now,
        )
        .all()
    )

    for appointment in upcoming:
        minutes_until = (appointment.scheduled_at - now).total_seconds() / 60
        hours_until = minutes_until / 60

        # Lembrete de 24h (janela: entre 24h e 23h antes)
        if settings.reminder_hours_before > 0:
            target_h = settings.reminder_hours_before
            if (
                not appointment.reminder_24h_sent
                and target_h * 60 >= minutes_until > (target_h - 1) * 60
            ):
                success = await send_reminder(
                    db, whatsapp, appointment,
                    hours_before=target_h,
                    message_type=MessageType.reminder_24h,
                )
                stats["sent" if success else "failed"] += 1
                continue

        # Lembrete de 1h (janela: entre 1h e 0h antes)
        if settings.reminder_hours_before_2 > 0:
            target_h2 = settings.reminder_hours_before_2
            if (
                not appointment.reminder_1h_sent
                and target_h2 * 60 >= minutes_until > (target_h2 - 1) * 60
            ):
                success = await send_reminder(
                    db, whatsapp, appointment,
                    hours_before=target_h2,
                    message_type=MessageType.reminder_1h,
                )
                stats["sent" if success else "failed"] += 1
                continue

        stats["skipped"] += 1

    logger.info(
        f"Rodada de lembretes concluída — enviados: {stats['sent']}, "
        f"falhas: {stats['failed']}, sem ação: {stats['skipped']}"
    )
    return stats
