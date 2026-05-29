from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.agent.messaging_agent import MessagingAgent
from app.models.message_log import MessageLog, MessageType
from app.schemas.message import (
    SendMessageRequest,
    BroadcastRequest,
    MessageLogResponse,
    SendMessageResponse,
)
from app.services.whatsapp import WhatsAppService

router = APIRouter(prefix="/messages", tags=["Mensagens"])


@router.post("/send", response_model=SendMessageResponse, summary="Enviar mensagem para um cliente")
async def send_message(payload: SendMessageRequest, db: Session = Depends(get_db)):
    agent = MessagingAgent(db)
    if payload.supabase_client_id:
        result = await agent.send_to_supabase_client(
            supabase_client_id=payload.supabase_client_id,
            content=payload.content,
            message_type=payload.message_type,
        )
    else:
        result = await agent.send_to_customer(
            customer_id=payload.customer_id,
            content=payload.content,
            message_type=payload.message_type,
        )
    return result


@router.post("/broadcast", summary="Enviar mensagem para múltiplos clientes")
async def broadcast_message(payload: BroadcastRequest, db: Session = Depends(get_db)):
    agent = MessagingAgent(db)
    if payload.supabase_client_ids:
        results = {"total": len(payload.supabase_client_ids), "sent": 0, "failed": 0, "details": []}
        for client_uuid in payload.supabase_client_ids:
            result = await agent.send_to_supabase_client(
                supabase_client_id=client_uuid,
                content=payload.content,
                message_type=MessageType.promotional,
            )
            results["sent" if result["success"] else "failed"] += 1
            results["details"].append({**result, "supabase_client_id": client_uuid})
        return results
    elif payload.customer_ids:
        return await agent.broadcast(payload.customer_ids, payload.content)
    raise HTTPException(status_code=400, detail="Informe customer_ids ou supabase_client_ids")


@router.post(
    "/appointments/{appointment_id}/remind",
    response_model=SendMessageResponse,
    summary="Disparar lembrete manual para um agendamento",
)
async def trigger_reminder(
    appointment_id: int,
    hours_before: int = 24,
    db: Session = Depends(get_db),
):
    agent = MessagingAgent(db)
    return await agent.trigger_appointment_reminder(appointment_id, hours_before)


@router.get("/logs", response_model=List[MessageLogResponse], summary="Histórico de mensagens")
def list_message_logs(
    customer_id: int = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(MessageLog)
    if customer_id:
        query = query.filter(MessageLog.customer_id == customer_id)
    return query.order_by(MessageLog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/status/whatsapp", summary="Verificar status da conexão WhatsApp")
async def whatsapp_status():
    svc = WhatsAppService()
    connected = await svc.check_instance()
    return {
        "connected": connected,
        "instance": svc.instance,
        "message": "WhatsApp conectado ✅" if connected else "WhatsApp desconectado ❌",
    }
