"""
Contrato base para todos los modelos de predicción.
Principio Open/Closed: nuevo modelo = nueva clase que hereda de PredictionModel.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


from src.models.match_data import MatchData


@dataclass
class PredictionResult:
    """Resultado de una predicción."""
    home_win_prob: float   # 0.0 - 1.0
    draw_prob: float       # 0.0 - 1.0
    away_win_prob: float   # 0.0 - 1.0
    
    over_2_5_prob: float   # Probabilidad over 2.5 goles
    under_2_5_prob: float  # Probabilidad under 2.5 goles
    
    confidence: float      # % de confianza (0-100)
    recommended_bet: str  # "1", "X", "2", "Over 2.5", "Under 2.5", "No bet"
    stake: float          # Unidad recomendada (ej: 1.灰色 = 1 unidad)


class PredictionModel(ABC):
    """Contrato que TODO modelo de predicción debe cumplir."""
    
    @abstractmethod
    def train(self, historical_data: list[MatchData]) -> None:
        """Entrena el modelo con datos históricos."""
        ...
    
    @abstractmethod
    def predict(self, match: MatchData) -> PredictionResult:
        """Predice resultado de UN partido."""
        ...
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Nombre del modelo (para logs)."""
        ...
