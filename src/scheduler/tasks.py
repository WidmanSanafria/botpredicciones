"""
Scheduler de tareas automáticas para botPredicciones.
Envía picks diarios al canal de Telegram con las mejores oportunidades.
"""

from __future__ import annotations

import logging
from src.scheduler.results_check import ResultsChecker
from datetime import datetime, timedelta
from typing import Optional

from zoneinfo import ZoneInfo

from telegram import Bot

from src.config import settings
from src.models.football_api import FootballAPIClient
from src.models.match_data import MatchData
from src.models.poisson import PoissonModel

logger = logging.getLogger(__name__)


class DailyPicksScheduler:
    """
    Scheduler que envía picks diarios al canal de Telegram.
    Corre automáticamente según la hora configurada en .env
    """

    def __init__(self):
        self.model = PoissonModel()
        self.bot = None
        self._sent_today = set()  # Cache para no repetir picks

    async def initialize(self):
        """Inicializa el bot de Telegram para enviar mensajes."""
        self.bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)

    async def send_daily_picks(self, test_mode: bool = False):
        """
        Genera y envía picks del día al canal de Telegram.
        
        Args:
            test_mode: Si True, usa datos simulados para no gastar API requests.
                      Útil para pruebas sin tocar el límite diario.
        """
        if self.bot is None:
            await self.initialize()

        logger.info(f"{'🧪 TEST' if test_mode else '📅'} Generando picks del día...")

        try:
            if test_mode:
                picks = await self._generate_test_picks()
            else:
                picks = await self._generate_real_picks()

            # Registrar picks para verificación posterior
            results_checker = ResultsChecker()
            for pick in picks:
                results_checker.record_pick(
                    match=f"{pick['home']} vs {pick['away']}",
                    prediction=pick['bet'],
                    odds=pick.get('prob_1', 1.0),
                    confidence=pick['confidence']
                )

            if not picks:
                # Siempre enviar mensaje informativo aunque no haya picks
                message = (
                    "📅 *Picks del Día — Sin apuestas recomendadas*\n\n"
                    "🤖 El modelo evaluó los partidos del día y *no encontró "
                    f"oportunidades con confianza ≥ {settings.DEFAULT_CONFIDENCE_THRESHOLD}%*.\n\n"
                    "💡 *Interpretación:*\n"
                    "• Los partidos de hoy son muy parejos o impredecibles\n"
                    "• Es válido NO apostar cuando la confianza es baja\n"
                    "• El bankroll se mantiene intacto\n\n"
                    "⏰ Próximo análisis: mañana"
                )
                await self.bot.send_message(
                    chat_id=settings.TELEGRAM_ADMIN_ID,
                    text=message,
                    parse_mode="Markdown",
                )
                logger.info("Mensaje informativo enviado (sin picks destacados).")
                return

            # Construir mensaje
            message = self._format_picks_message(picks)

            # Enviar al canal de información
            await self.bot.send_message(
                chat_id=settings.TELEGRAM_INFO_CHANNEL_ID,
                text=message,
                parse_mode="Markdown",
            )

            if test_mode:
                # En modo test, también enviar al admin
                await self.bot.send_message(
                    chat_id=settings.TELEGRAM_ADMIN_ID,
                    text=f"🧪 *TEST MODE* — Pick de prueba enviado:\n\n{message}",
                    parse_mode="Markdown",
                )

            logger.info(f"✅ {len(picks)} picks enviados al canal.")

        except Exception as e:
            logger.error(f"Error enviando picks: {e}")
            # Notificar al admin del error
            try:
                await self.bot.send_message(
                    chat_id=settings.TELEGRAM_ADMIN_ID,
                    text=f"❌ Error en scheduler:\n```\n{str(e)}\n```",
                    parse_mode="Markdown",
                )
            except Exception:
                pass

    async def _generate_test_picks(self) -> list[dict]:
        """Genera picks de prueba con datos simulados (no consume API)."""
        logger.info("🧪 Generando picks de TEST (datos simulados)")

        # Partidos simulados con valor esperado
        test_matches = [
            {"home": "Barcelona", "away": "Real Madrid", "league": "La Liga", "time": "16:00"},
            {"home": "Man City", "away": "Liverpool", "league": "Premier League", "time": "13:30"},
            {"home": "Bayern Munich", "away": "Dortmund", "league": "Bundesliga", "time": "15:30"},
        ]

        picks = []
        for match_data in test_matches:
            # Generar predicción con valores simulados variados
            match = MatchData(
                home_team=match_data["home"],
                away_team=match_data["away"],
                league=match_data["league"],
                home_goals_scored_avg=2.1,
                home_goals_conceded_avg=0.9,
                away_goals_scored_avg=1.4,
                away_goals_conceded_avg=1.6,
            )
            result = self.model.predict(match)

            # Solo picks con confianza ≥ 55%
            if result.confidence >= settings.DEFAULT_CONFIDENCE_THRESHOLD:
                picks.append({
                    "home": match_data["home"],
                    "away": match_data["away"],
                    "league": match_data["league"],
                    "time": match_data["time"],
                    "bet": result.recommended_bet,
                    "confidence": result.confidence,
                    "prob_1": result.home_win_prob,
                    "prob_x": result.draw_prob,
                    "prob_2": result.away_win_prob,
                })

        return picks

    async def _generate_real_picks(self) -> list[dict]:
        """Genera picks con datos reales de API-FOOTBALL."""
        # TODO: Implementar con requests a API real
        # Esto requiere:
        # 1. Buscar fixtures del día con FootballAPIClient
        # 2. Obtener estadísticas de cada equipo
        # 3. Generar predicciones y filtrar por valor
        # 4. Retornar picks filtrados por confianza
        logger.warning("Real picks aún no implementados (próximo sprint)")
        return await self._generate_test_picks()  # Fallback temporal

    def _format_picks_message(self, picks: list[dict]) -> str:
        """Formatea la lista de picks para Telegram."""
        now = datetime.now(ZoneInfo(settings.TIMEZONE))
        
        lines = [
            f"📅 *Picks del Día — {now.strftime('%d/%m/%Y')}*\n",
            f"🤖 Modelo: Poisson v1 | Confianza mínima: {settings.DEFAULT_CONFIDENCE_THRESHOLD}%\n",
            "━" * 30,
        ]

        for i, pick in enumerate(picks, 1):
            emoji = "🟢" if pick["confidence"] >= 70 else "🟡"
            lines.append(
                f"\n🏆 *Pick {i}: {pick['home']} vs {pick['away']}*"
                f"\n🏆 Liga: {pick['league']}"
                f"\n🎯 Apuesta: `{pick['bet']}`"
                f"\n{emoji} Confianza: `{pick['confidence']:.1f}%`"
                f"\n📊 1X2: {pick['prob_1']:.0%} | {pick['prob_x']:.0%} | {pick['prob_2']:.0%}"
            )

        lines.append(
            "\n━" * 30 + "\n"
            "⚠️ _Estas predicciones son orientativas._"
            "\n_Úsala como referencia, no como verdad absoluta._"
        )

        return "\n".join(lines)


async def run_daily_picks(test_mode: bool = False):
    """Función de conveniencia para ejecutar el scheduler."""
    scheduler = DailyPicksScheduler()
    await scheduler.send_daily_picks(test_mode=test_mode)


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_daily_picks(test_mode=True))
