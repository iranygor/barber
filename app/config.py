from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Barber - Agente de Mensagens"
    debug: bool = False

    # Banco de dados local (SQLite) — usado no modo standalone
    database_url: str = "sqlite:///./barber.db"

    # Supabase — integração com painel Barbeiro
    # Use a service_role key (Settings > API no painel Supabase) para acesso server-side
    supabase_url: str = ""
    supabase_key: str = ""
    # Opcional: filtra agendamentos de um barbeiro específico (UUID do barber)
    supabase_barber_id: str = ""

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

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
