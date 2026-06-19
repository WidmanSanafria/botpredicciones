"""
Verificación de resultados al finalizar el día.
Compara predicciones del modelo con resultados reales para aprendizaje.
"""
import json
import logging
from datetime import datetime
from pathlib import Path

from telegram import Bot

from src.config import settings

logger = logging.getLogger(__name__)

RESULTS_FILE = Path("data/daily_picks.json")


class ResultsChecker:
    """Verifica resultados diarios y envía reporte al admin."""

    def __init__(self):
        self.bot: Bot | None = None

    async def initialize(self):
        if self.bot is None:
            from telegram import Bot
            self.bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)

    def record_pick(self, match: str, prediction: str, odds: float, confidence: float):
        """Registra una predicción en el archivo diario."""
        today = datetime.now().strftime("%Y-%m-%d")
        
        if RESULTS_FILE.exists():
            data = json.loads(RESULTS_FILE.read_text())
        else:
            data = {}
        
        if today not in data:
            data[today] = []
        
        data[today].append({
            "match": match,
            "prediction": prediction,
            "odds": odds,
            "confidence": confidence,
            "result": None,  # Se actualizará más tarde
            "checked": False
        })
        
        RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_FILE.write_text(json.dumps(data, indent=2))

    def update_result(self, match: str, result: str):
        """Actualiza el resultado de un partido."""
        if not RESULTS_FILE.exists():
            return
        
        data = json.loads(RESULTS_FILE.read_text())
        today = datetime.now().strftime("%Y-%m-%d")
        
        if today in data:
            for pick in data[today]:
                if pick["match"] == match:
                    pick["result"] = result
                    pick["checked"] = True
                    break
        
        RESULTS_FILE.write_text(json.dumps(data, indent=2))

    async def check_daily_results(self):
        """Verifica resultados del día y envía reporte."""
        await self.initialize()
        today = datetime.now().strftime("%Y-%m-%d")
        
        if not RESULTS_FILE.exists():
            await self.bot.send_message(
                chat_id=settings.TELEGRAM_ADMIN_ID,
                text=f"📊 *Resultados del {today}*\n\nNo hay picks registrados hoy.",
                parse_mode="Markdown"
            )
            return
        
        data = json.loads(RESULTS_FILE.read_text())
        picks = data.get(today, [])
        
        if not picks:
            await self.bot.send_message(
                chat_id=settings.TELEGRAM_ADMIN_ID,
                text=f"📊 *Resultados del {today}*\n\nNo hay picks registrados hoy.",
                parse_mode="Markdown"
            )
            return
        
        aciertos = [p for p in picks if p["result"] == "WIN"]
        fallidos = [p for p in picks if p["result"] == "LOSS"]
        pendientes = [p for p in picks if p["result"] is None]
        
        total = len(picks)
        accuracy = len(aciertos) / total * 100 if total > 0 else 0
        
        message = (
            f"📊 *Resultados del {today}*\n\n"
            f"📋 Total picks: {total}\n"
            f"✅ Ganados: {len(aciertos)}\n"
            f"❌ Perdidos: {len(fallidos)}\n"
            f"⏳ Pendientes: {len(pendientes)}\n\n"
            f"🎯 Accuracy: {accuracy:.1f}%"
        )
        
        await self.bot.send_message(
            chat_id=settings.TELEGRAM_ADMIN_ID,
            text=message,
            parse_mode="Markdown"
        )
        
        logger.info(f"Resultados del día: {len(aciertos)}/{total} (acc: {accuracy:.1f}%)")
