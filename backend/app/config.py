from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação carregadas de variáveis de ambiente."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql+psycopg://jwhelper:jwhelper_secret_change_me@localhost:5432/relatorios"

    # Security / JWT
    jwt_secret_key: str = "troque_esta_chave_secreta_em_producao_min_32_chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Initial Admin Bootstrap
    initial_admin_name: str = "Administrador"
    initial_admin_username: str = "admin"
    initial_admin_email: str = "admin@exemplo.com"
    initial_admin_password: str = "admin123_trocar"

    # SMTP
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    smtp_use_ssl: bool = False
    smtp_from_email: str = "relatorios@congregacao.local"
    smtp_from_name: str = "Relatórios de Campo"

    # Scheduler (dias 18 e 19 de cada mês)
    scheduler_enabled: bool = True
    scheduler_timezone: str = "America/Sao_Paulo"
    scheduler_days: str = "18,19"
    scheduler_hour: int = 8
    scheduler_minute: int = 0

    # CORS
    cors_origins: str = "*"


@lru_cache
def get_settings() -> Settings:
    return Settings()
