"""
Punto de entrada principal del bot de predicciones.
Integra polling de Telegram + scheduler de picks automáticos.
"""

import os
import asyncio
import logging
import sys
from datetime import time

from telegram import Update
from telegram.ext import Application

from src.bot.telegram_bot import PredictionBot
from src.config import settings
from src.scheduler.tasks import run_daily_picks
from src.scheduler.results_check import ResultsChecker

def setup_logging():
    """Configura logging estructurado."""
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        level=getattr(logging, settings.LOG_LEVEL),
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )


async def _send_test_pick(context):
    """Envía un pick de prueba inmediato al admin."""
    logger = logging.getLogger(__name__)
    logger.info("🧪 Enviando pick de prueba...")
    try:
        await run_daily_picks(test_mode=True)
    except Exception as e:
        logger.error(f"Error en pick de prueba: {e}")


async def _scheduled_daily_picks(context):
    """Tarea diaria: envía picks al canal de Telegram."""
    logger = logging.getLogger(__name__)
    logger.info("📅 Ejecutando picks diarios automáticos...")
    try:
        await run_daily_picks(test_mode=False)
    except Exception as e:
        logger.error(f"Error en picks diarios: {e}")


async def _check_results(context):
    """Tarea nocturna: verifica resultados del día."""
    logger = logging.getLogger(__name__)
    logger.info("🔍 Verificando resultados del día...")
    try:
        checker = ResultsChecker()
        await checker.check_daily_results()
    except Exception as e:
        logger.error(f"Error en verificación de resultados: {e}")


def main():
    """Inicia el bot de Telegram con scheduler integrado."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("🤖 Iniciando botPredicciones...")
    logger.info(f"📊 Modelo: Poisson v1 | Umbral: {settings.DEFAULT_CONFIDENCE_THRESHOLD}%")
    logger.info(f"⏰ Zona horaria: {settings.TIMEZONE}")
    
    # Crear bot y application
    bot = PredictionBot()
    application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
    bot.application = application
    
    # Registrar handlers del bot
    bot.register_handlers(application)
    
    # === Scheduler con job_queue ===
    # 1. Pick de prueba 15 segundos después de arrancar
    application.job_queue.run_once(
        callback=_send_test_pick,
        when=15,  # segundos
        name="test_pick",
    )
    
    # 2. Picks diarios a la hora configurada (por defecto 10:30 AM)
    schedule_hour = int(settings.NIGHTLY_BATCH_HOUR)
    schedule_minute = int(settings.NIGHTLY_BATCH_MINUTE)
    
    application.job_queue.run_daily(
        callback=_scheduled_daily_picks,
        time=time(hour=schedule_hour, minute=schedule_minute),
        name="daily_picks",
    )
    
    # 3. Verificación de resultados a las 23:00
    application.job_queue.run_daily(
        callback=_check_results,
        time=time(hour=23, minute=0),
        name="daily_results_check",
    )
    
    logger.info(f"📅 Scheduler: picks {schedule_hour:02d}:{schedule_minute:02d} | resultados 23:00")
    logger.info("🚀 Bot + Scheduler iniciados. Esperando mensajes...")
    
    # Iniciar bot según modo: webhook o polling
    if settings.BOT_MODE == "webhook":
        port = int(os.environ.get("PORT", settings.PORT))
        webhook_url = settings.WEBHOOK_URL or os.environ.get("WEBHOOK_URL")
        
        if not webhook_url:
            logger.error("WEBHOOK_URL no configurada. Usa BOT_MODE=polling o configura WEBHOOK_URL")
            return
        
        logger.info(f"🌐 Iniciando en modo WEBHOOK (puerto {port})...")
        application.run_webhook(
            listen="0.0.0.0",
            port=port,
            webhook_url=webhook_url,
        )
    else:
        logger.info("🔍 Iniciando en modo POLLING...")
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
