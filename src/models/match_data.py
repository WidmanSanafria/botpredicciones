from dataclasses import dataclass
from typing import Optional


@dataclass
class MatchData:
    """Datos de un partido para predecir."""
    home_team: str
    away_team: str
    league: str
    
    # Histórico (para Poisson: goles esperados)
    home_goals_scored_avg: float = 0.0      # Goles a favor local (promedio)
    home_goals_conceded_avg: float = 0.0    # Goles en contra local (promedio)
    away_goals_scored_avg: float = 0.0      # Goles a favor visitante (promedio)
    away_goals_conceded_avg: float = 0.0    # Goles en contra visitante (promedio)
    
    # Opcional: forma reciente
    home_last_5_points: Optional[int] = None   # Puntos en últimos 5
    away_last_5_points: Optional[int] = None
