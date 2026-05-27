from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Barber - Agente de Mensagens"
    debug: bool = False

    # Banco de dados
    database_url: str = "sqlite:///./barber.db"

    # Evolution API
    evolution_api_url: str = "http://localhost:8080"
    evolution_api_key: str = ""
    evolution_instance: str = "barber"

    # Configurações de lembrete
    reminder_hours_before: int = 24
    reminder_hours_before_2: int = 1

    # Fuso horário
    timezone: str = "America/Sao_Paulo"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
