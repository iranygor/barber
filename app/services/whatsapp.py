"""
Serviço de integração com a Evolution API para envio de mensagens WhatsApp.
Docs: https://doc.evolution-api.com
"""
import httpx
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class EvolutionAPIError(Exception):
    pass


class WhatsAppService:
    def __init__(self):
        self.base_url = settings.evolution_api_url.rstrip("/")
        self.api_key = settings.evolution_api_key
        self.instance = settings.evolution_instance
        self.headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json",
        }

    async def send_text(self, phone: str, message: str) -> dict:
        """
        Envia mensagem de texto via WhatsApp.

        Args:
            phone: Número no formato internacional sem + (ex: 5511999999999)
            message: Texto da mensagem

        Returns:
            Resposta da API
        """
        url = f"{self.base_url}/message/sendText/{self.instance}"
        payload = {
            "number": phone,
            "text": message,
        }

        logger.info(f"Enviando WhatsApp para {phone}...")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=self.headers)

        if response.status_code not in (200, 201):
            error_msg = f"Evolution API retornou {response.status_code}: {response.text}"
            logger.error(error_msg)
            raise EvolutionAPIError(error_msg)

        logger.info(f"Mensagem enviada com sucesso para {phone}")
        return response.json()

    async def check_instance(self) -> bool:
        """Verifica se a instância do WhatsApp está conectada."""
        url = f"{self.base_url}/instance/connectionState/{self.instance}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=self.headers)
            data = response.json()
            state = data.get("instance", {}).get("state", "")
            return state == "open"
        except Exception as e:
            logger.error(f"Erro ao verificar instância: {e}")
            return False


# Instância singleton do serviço
whatsapp_service = WhatsAppService()
