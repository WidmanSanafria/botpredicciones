"""
Configuración centralizada del bot.
Lee variables de entorno desde .env o del entorno del sistema.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Todas las configuraciones del bot en un solo lugar."""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    
    # === Telegram ===
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_INFO_CHANNEL_ID: str = ""
    TELEGRAM_AUTOBET_CHANNEL_ID: str = ""
    TELEGRAM_ADMIN_ID: str = ""
    
    # === APIs externas ===
    API_SPORTS_KEY: str = ""
    FOOTBALL_DATA_TOKEN: str = ""
    THE_ODDS_API_KEY: str = ""
    ODDS_API_IO_KEY: str = ""
    
    # === Odds & Filtros ===
    ODDS_FILTER_BY_CONFIDENCE: bool = False
    
    # === Database ===
    DATABASE_URL: str = "postgresql+asyncpg://botapuestas:botapuestas@localhost:5432/botapuestas"
    
    # === Bot Mode ===
    BOT_MODE: str = "polling"  # "polling" o "webhook"
    WEBHOOK_URL: str = ""  # URL pública del bot en Render
    PORT: int = 8000  # Puerto para webhook
    
    # === Configuración del Bot ===
    DEFAULT_CONFIDENCE_THRESHOLD: float = 55.0
    DEFAULT_BET_AMOUNT: float = 10.0
    DEFAULT_DAILY_ALERT_LIMIT: int = 10
    TIMEZONE: str = "America/Guayaquil"
    
    # === Scheduler ===
    NIGHTLY_BATCH_HOUR: int = 7  # ⏰ Picks diarios a las 7:00 AM
    NIGHTLY_BATCH_MINUTE: int = 0
    RESULTS_UPDATE_HOUR: int = 6
    RESULTS_UPDATE_MINUTE: int = 0
    
    # === Logging ===
    LOG_LEVEL: str = "INFO"


# Instancia única que usa todo el proyecto
settings = Settings()
