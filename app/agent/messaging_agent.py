"""
Agente de mensagens: orquestra o envio de mensagens WhatsApp para os clientes.

Responsabilidades:
- Envio manual (mensagem para um cliente específico)
- Envio em massa (broadcast para lista de clientes)
- Disparo imediato de lembrete para um agendamento
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.appointment import Appointment
from app.models.message_log import MessageLog, MessageType, MessageStatus
from app.services.whatsapp import WhatsAppService, EvolutionAPIError

logger = logging.getLogger(__name__)


class MessagingAgent:
    """Agente responsável pelo envio de mensagens WhatsApp aos clientes."""

    def __init__(self, db: Session):
        self.db = db
        self.whatsapp = WhatsAppService()

    async def send_to_customer(
        self,
        customer_id: int,
        content: str,
        message_type: MessageType = MessageType.manual,
        appointment_id: Optional[int] = None,
    ) -> dict:
        """
        Envia uma mensagem para um cliente específico.

        Args:
            customer_id: ID do cliente
            content: Texto da mensagem
            message_type: Tipo da mensagem (padrão: manual)
            appointment_id: Opcional — ID do agendamento relacionado

        Returns:
            dict com success, message e log_id
        """
        customer = self.db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            return {"success": False, "message": f"Cliente #{customer_id} não encontrado.", "log_id": None}

        if not customer.active:
            return {"success": False, "message": f"Cliente {customer.name} está inativo.", "log_id": None}

        log = MessageLog(
            customer_id=customer_id,
            appointment_id=appointment_id,
            message_type=message_type,
            phone=customer.phone,
            content=content,
            status=MessageStatus.pending,
        )
        self.db.add(log)
        self.db.flush()

        try:
            await self.whatsapp.send_text(customer.phone, content)
            log.status = MessageStatus.sent
            log.sent_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.info(f"Mensagem enviada para {customer.name} ({customer.phone})")
            return {
                "success": True,
                "message": f"Mensagem enviada para {customer.name}.",
                "log_id": log.id,
            }
        except EvolutionAPIError as e:
            log.status = MessageStatus.failed
            log.error_message = str(e)
            self.db.commit()
            logger.error(f"Falha ao enviar para {customer.phone}: {e}")
            return {
                "success": False,
                "message": f"Erro ao enviar mensagem: {e}",
                "log_id": log.id,
            }

    async def broadcast(self, customer_ids: list[int], content: str) -> dict:
        """
        Envia uma mensagem para múltiplos clientes.

        Returns:
            dict com total, sent, failed e logs
        """
        results = {"total": len(customer_ids), "sent": 0, "failed": 0, "details": []}

        for customer_id in customer_ids:
            result = await self.send_to_customer(
                customer_id=customer_id,
                content=content,
                message_type=MessageType.promotional,
            )
            if result["success"]:
                results["sent"] += 1
            else:
                results["failed"] += 1
            results["details"].append({**result, "customer_id": customer_id})

        logger.info(
            f"Broadcast concluído — enviados: {results['sent']}, falhas: {results['failed']}"
        )
        return results

    async def trigger_appointment_reminder(self, appointment_id: int, hours_before: int = 24) -> dict:
        """
        Dispara imediatamente um lembrete para um agendamento específico.
        Útil para testes ou reenvios manuais.
        """
        appointment = (
            self.db.query(Appointment)
            .filter(Appointment.id == appointment_id)
            .first()
        )
        if not appointment:
            return {"success": False, "message": f"Agendamento #{appointment_id} não encontrado.", "log_id": None}

        from app.services.reminder import send_reminder
        message_type = MessageType.reminder_24h if hours_before >= 24 else MessageType.reminder_1h

        success = await send_reminder(
            db=self.db,
            whatsapp=self.whatsapp,
            appointment=appointment,
            hours_before=hours_before,
            message_type=message_type,
        )

        return {
            "success": success,
            "message": "Lembrete enviado!" if success else "Falha ao enviar lembrete.",
            "log_id": None,
        }
