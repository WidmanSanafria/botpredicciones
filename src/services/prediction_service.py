"""
Servicio de generación de predicciones con datos reales de API-FOOTBALL.
Conecta el bot con el modelo Poisson y la API externa.
"""

from __future__ import annotations

import logging
from typing import Optional

from src.models.football_api import FootballAPIClient, Fixture, TeamStats
from src.models.match_data import MatchData
from src.models.poisson import PoissonModel, PredictionResult

logger = logging.getLogger(__name__)


class PredictionService:
    """
    Servicio de predicciones que integra API-FOOTBALL con modelo Poisson.
    """

    def __init__(self):
        self.model = PoissonModel()

    async def predict_by_teams(
        self,
        home_team_name: str,
        away_team_name: str,
        league_name: Optional[str] = None,
    ) -> Optional[PredictionResult]:
        """
        Gener Rostro predicción para un partido entre dos equipos usando datos reales.
        
        Args:
            home_team_name: Nombre del equipo local
            away_team_name: Nombre del equipo visitante
            league_name: Opcional, nombre de la liga para filtrar
        
        Returns:
            PredictionResult o None si no se encuentran datos
        """
        async with FootballAPIClient() as client:
            # 1. Buscar fixtures próximos
            now = 2025  # Simplificado: usar temporada actual
            fixtures = await client.get_fixtures(
                season=str(now),
                next=10,  # Próximos 10 partidos
            )

            # Filtrar por nombres/XMLSchema de equipos
            matching = [
                f for f in fixtures
                if home_team_name.lower() in f.home_team.name.lower()
                or away_team_name.lower() in f.away_team.name.lower()
            ]

            if not matching:
                logger.warning(f"No se encontró fixture para {home_team_name} vs {away_team_name}")
                return None

            fixture = matching[0]  # Tomar el primero
            
            # 2. Obtener estadísticas de ambos equipos en la liga
            home_stats = await client.get_team_stats(
                team_id=fixture.home_team.id,
                league_id=fixture.league_id,
                season=now,
            )
            
            away_stats = await client.get_team_stats(
                team_id=fixture.away_team.id,
                league_id=fixture.league_id,
                season=now,
            )

            # 3. Construir MatchData con datos reales
            match = self._build_match_data(fixture, home_stats, away_stats)
            
            # 4. Generar predicción
            result = self.model.predict(match)
            
            # Añadir metadata del partido
            result.fixture_id = fixture.id
            result.home_team_name = fixture.home_team.name
            result.away_team_name = fixture.away_team.name
            
            return result

    def _build_match_data(
        self,
        fixture: Fixture,
        home_stats: Optional[TeamStats],
        away_stats: Optional[TeamStats],
    ) -> MatchData:
        """
        Construye MatchData desde datos de API.
        Si no hay stats, usa valores por defecto razonables.
        """
        # Defaults si API no tiene stats disponibles
        if home_stats is None or home_stats.played == 0:
            home_scored = 1.5
            home_conceded = 1.2
        else:
            home_scored = home_stats.goals_for / max(home_stats.played, 1)
            home_conceded = home_stats.goals_against / max(home_stats.played, 1)

        if away_stats is None or away_stats.played == 0:
            away_scored = 1.3
            away_conceded = 1.4
        else:
            away_scored = away_stats.goals_for / max(away_stats.played, 1)
            away_conceded = away_stats.goals_against / max(away_stats.played, 1)

        return MatchData(
            home_team=fixture.home_team.name,
            away_team=fixture.away_team.name,
            league=str(fixture.league_id),
            home_goals_scored_avg=round(home_scored, 2),
            home_goals_conceded_avg=round(home_conceded, 2),
            away_goals_scored_avg=round(away_scored, 2),
            away_goals_conceded_avg=round(away_conceded, 2),
        )