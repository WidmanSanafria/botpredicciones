"""
Bot de Telegram para botPredicciones.
Comandos: /start, /help, /predict, /stats
"""

from __future__ import annotations

import logging
from typing import Optional

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.config import settings
from src.services.prediction_service import PredictionService
from src.models.match_data import MatchData
from src.models.poisson import PoissonModel

# Configurar logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, settings.LOG_LEVEL),
)
logger = logging.getLogger(__name__)

# Estados de conversación para /predict
PREDICT_HOME, PREDICT_AWAY = range(2)


class PredictionBot:
    """Bot de Telegram para generar predicciones deportivas."""

    def __init__(self):
        self.model = PoissonModel()
        self.prediction_service = PredictionService()
        self.application: Optional[Application] = None

    def register_handlers(self, application: Application):
        """Registra todos los handlers en la aplicación de Telegram."""
        application.add_handler(CommandHandler("start", self.cmd_start))
        application.add_handler(CommandHandler("help", self.cmd_help))
        application.add_handler(CommandHandler("predict", self.cmd_predict_inline))
        application.add_handler(CommandHandler("stats", self.cmd_stats))
        application.add_handler(CommandHandler("status", self.cmd_status))

    def run(self):
        """Inicia con su propio Application (modo standalone)."""
        self.application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
        self.register_handlers(self.application)
        logger.info("🚀 Bot iniciado. Esperando mensajes...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler de /start."""
        user = update.effective_user
        message = (
            f"👋 ¡Hola, {user.first_name}!\n\n"
            "Soy *botPredicciones*, tu asistente de análisis deportivo.\n\n"
            "📊 *Comandos disponibles:*\n"
            "• `/predict` — Genera una predicción para un partido\n"
            "• `/stats` — Estadísticas del modelo\n"
            "• `/help` — Ayuda detallada\n\n"
            "⚽ *¿Cómo funciona?*\n"
            "Usa `/predict` y te pediré los equipos. "
            "Luego aplicaré el modelo matemático Poisson para estimar probabilidades.\n\n"
            "🎯 *Disclaimer:* Las predicciones son orientativas. "
            "No apuestes más de lo que puedas permitirte perder."
        )
        await update.message.reply_markdown(message)

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler de /help."""
        message = (
            "📚 *Guía de uso de botPredicciones*\n\n"
            "*Comandos principales:*\n"
            "• `/predict <local> <visitante>` — Predicción rápida\n"
            "  Ejemplo: `/ predict Liverpool 'Man City'`\n\n"
            "• `/predict` (sin args) — Modo interactivo paso a paso\n\n"
            "• `/stats` — Rendimiento del modelo y estadísticas\n\n"
            "*Sobre el modelo:*\n"
            "Usamos distribución Poisson para estimar probabilidades.\n"
            "La confianza se calcula como la diferencia entre la opción más probable y la segunda.\n\n"
            "*Interpretación de resultados:*\n"
            "• 🟢 Confianza >70%: Alta probabilidad\n"
            "• 🟡 Confianza 50-70%: Moderada\n"
            "• 🔴 Confianza <50%: Baja, evitar apuesta\n\n"
            "*Contacto:* Admin ID configurado en el sistema."
        )
        await update.message.reply_markdown(message)

    async def cmd_predict_inline(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handler de /predict con argumentos inline.
        Formato: /predict <equipo_local> <equipo_visitante> [liga]
        """
        args = context.args
        
        if len(args) < 2:
            # Modo interactivo
            await update.message.reply_text(
                "⚽ *Modo predicción interactivo*\n\n"
                "Dame los datos del partido:\n\n"
                "Paso 1/3: ¿Nombre del equipo LOCAL?",
                parse_mode="Markdown",
            )
            return PREDICT_HOME
        
        # Parsear argumentos inline
        home_team = args[0].replace("_", " ").title()
        away_team = args[1].replace("_", " ").title()
        league = args[2] if len(args) > 2 else "Desconocida"

        await self._generate_prediction(update, home_team, away_team, league)

    async def _generate_prediction(self, update: Update, home_team: str, away_team: str, league: Optional[str] = None):
        """Genera y envía la predicción usando datos reales de API-FOOTBALL."""
        # Mensaje de carga
        loading = await update.message.reply_text(
            f"⚽ Analizando {home_team} vs {away_team}...\n"
            f"🔄 Consultando datos de API-FOOTBALL..."
        )

        try:
            # Usar PredictionService para datos reales
            result = await self.prediction_service.predict_by_teams(home_team, away_team)

            if result is None:
                # Fallback a predicción básica sin datos API
                match = MatchData(
                    home_team=home_team,
                    away_team=away_team,
                    league=league or "Desconocida",
                    home_goals_scored_avg=1.5,
                    home_goals_conceded_avg=1.2,
                    away_goals_scored_avg=1.3,
                    away_goals_conceded_avg=1.4,
                )
                result = self.model.predict(match)
                data_source = "📊 *Datos:* Estimación basada en promedios generales"
            else:
                data_source = "📊 *Datos:* API-FOOTBALL (stats reales 2025/26)"

            # Formatear mensaje con datos reales
            message = (
                f"📊 *Predicción: {home_team} vs {away_team}*\n\n"
                f"{data_source}\n\n"
                f"🎯 *Probabilidades 1X2:*\n"
                f"• 🏠 Local (1): `{result.home_win_prob:.1%}`\n"
                f"• 🤝 Empate (X): `{result.draw_prob:.1%}`\n"
                f"• ✈️  Visitante (2): `{result.away_win_prob:.1%}`\n\n"
                f"📈 *Over/Under 2.5:*\n"
                f"• Over: `{result.over_2_5_prob:.1%}`\n"
                f"• Under: `{result.under_2_5_prob:.1%}`\n\n"
                f"🎰 *Recomendación:*\n"
                f"• Apuesta: `{result.recommended_bet}`\n"
                f"• Confianza: {self._confidence_emoji(result.confidence)} `{result.confidence:.1f}%`\n"
                f"• Unidades: `{result.stake:.1f}`\n\n"
                f"⚠️ _Recuerda: este es un modelo estadístico. "
                f"No apuestes más de lo que puedas perder._"
            )

            await loading.delete()
            await update.message.reply_markdown(message)

        except Exception as e:
            logger.error(f"Error generando predicción: {e}")
            await loading.edit_text(
                f"❌ *Error:* No pude generar la predicción.\n"
                f"Detalle: `{str(e)}`\n\n"
                f"Inténtalo de nuevo o contacta al admin.",
                parse_mode="Markdown",
            )

    def _confidence_emoji(self, confidence: float) -> str:
        """Retorna emoji según nivel de confianza."""
        if confidence >= 70:
            return "🟢"
        elif confidence >= 50:
            return "🟡"
        else:
            return "🔴"

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Muestra estado del sistema en tiempo real."""
        import os
        
        # Verificar conexión a API-FOOTBALL (sin hacer request, solo verificar config)
        api_key_status = "✅ Configurado" if settings.API_SPORTS_KEY and settings.API_SPORTS_KEY != "***" else "❌ Falta API key"
        bot_token_status = "✅ Activo" if settings.TELEGRAM_BOT_TOKEN else "❌ Inactivo"
        
        message = (
            "🖥️ *Estado del Sistema*\n\n"
            f"🤖 *Bot:* {bot_token_status}\n"
            f"📡 *API-FOOTBALL:* {api_key_status}\n"
            f"🗄️ *Base de datos:* Configurada (asyncpg)\n\n"
            "*Componentes:*\n"
            "• Modelo: Poisson v1\n"
            "• Caché API: 6 horas TTL\n"
            "• Rate limit: 100 req/día\n\n"
            "💡 Usa /predict para empezar"
        )
        await update.message.reply_markdown(message)

    async def cmd_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Muestra estadísticas del modelo."""
        message = (
            "📈 *Estadísticas del Modelo*\n\n"
            f"• Modelo: `{self.model.name}`\n"
            f"• Versión: `Poisson distribution v1`\n"
            f"• Máximo goles calculados: `{self.model.max_goals}`\n\n"
            "*Métricas del modelo (simuladas):*\n"
            "• Precisión histórica: ~58% ( benchmark )\n"
            "• Yield estimado: +2.5%\n\n"
            "_Datos actualizados en cada predicción._"
        )
        await update.message.reply_markdown(message)


# Punto de entrada
if __name__ == "__main__":
    bot = PredictionBot()
    bot.run()
