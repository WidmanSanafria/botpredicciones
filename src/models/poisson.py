"""
Implementación del modelo Poisson para predicción de fútbol.
Fórmula: Prob(goles) = (e^(-λ) × λ^k) / k!
"""

import math
from typing import Optional

from scipy.stats import poisson as poisson_dist

from .base import PredictionModel, PredictionResult
from .match_data import MatchData


class PoissonModel(PredictionModel):
    """
    Modelo basado en Distribución Poisson.
    
    Concepto simple: si un equipo mete en promedio 2 goles por partido,
    Poisson te dice: ¿cuál es la probabilidad de que meta exactamente 0, 1, 2, 3... goles hoy?
    
    Ejemplo cotidiano: Es como predecir cuántos clientes entran a una tienda.
    Si en promedio entran 5 por hora, Poisson te dice cuántos esperar a las 3pm.
    """
    
    def __init__(self, max_goals: int = 10):
        self.max_goals = max_goals  # Límite superior para cálculo (0 a max_goals)
        self._trained = False
    
    @property
    def name(self) -> str:
        return "PoissonModel-V1"
    
    def train(self, historical_data: list[MatchData]) -> None:
        """
        Poisson no requiere 'entrenamiento' tradicional como ML.
        Solo calculamos medias/globals de goles.
        """
        # En versión avanzada: podríamos calcular λ por equipo basado en histórico
        self._trained = True
    
    def _calculate_lambda(self, match: MatchData) -> tuple[float, float]:
        """
        Calcula los λ (lambda = goles esperados) para ambos equipos.
        
        λ_local = (goles_a_favor_local + goles_en_contra_visitante) / 2
        λ_visitante = (goles_a_favor_visitante + goles_en_contra_local) / 2
        
        Ejemplo:
        - Local: mete 2.1, encaja 0.8 de media
        - Visitante: mete 1.3, encaja 1.5 de media
        
        λ_local = (2.1 + 1.5) / 2 = 1.8  (tiene chances de goles)
        λ_visitante = (1.3 + 0.8) / 2 = 1.05  (más bajo, local defiende bien)
        """
        lambda_home = (match.home_goals_scored_avg + match.away_goals_conceded_avg) / 2
        lambda_away = (match.away_goals_scored_avg + match.home_goals_conceded_avg) / 2
        
        return max(lambda_home, 0.1), max(lambda_away, 0.1)  # Mínimo 0.1 para evitar 0
    
    def _probability_matrix(self, lambda_home: float, lambda_away: float) -> tuple[float, float, float]:
        """
        Genera matriz de probabilidades para todos los resultados posibles (0-0 hasta max_goals-max_goals).
        
        Retorna: (prob_local_gana, prob_empate, prob_visitante_gana)
        """
        prob_home_win = prob_draw = prob_away_win = 0.0
        
        # Matrix: filas=goles local, columnas=goles visitante
        for home_goals in range(self.max_goals + 1):
            for away_goals in range(self.max_goals + 1):
                # P(local=hg, visitante=ag) = Poisson(hg, λ_local) × Poisson(ag, λ_away)
                prob = (poisson_dist.pmf(home_goals, lambda_home) * 
                        poisson_dist.pmf(away_goals, lambda_away))
                
                if home_goals > away_goals:
                    prob_home_win += prob
                elif home_goals == away_goals:
                    prob_draw += prob
                else:
                    prob_away_win += prob
        
        return prob_home_win, prob_draw, prob_away_win
    
    def _calculate_over_under(self, lambda_home: float, lambda_away: float) -> tuple[float, float]:
        """Calcula probabilidad de Over/Under 2.5 goles."""
        total_goals = lambda_home + lambda_away
        
        # Prob de que haya MÁS de 2.5 goles = 1 - P(0,1,2 goles en total approx)
        # Simplificación usando Poisson acumulada
        prob_under = sum(poisson_dist.pmf(k, total_goals) for k in range(3))
        prob_over = 1 - prob_under
        
        return prob_over, prob_under
    
    def _calculate_confidence(self, prob_home: float, prob_draw: float, prob_away: float) -> float:
        """
        Confianza = diferencia entre la prob más alta y la segunda más alta.
        
        Ejemplo:
        - Local 60%, Empate 25%, Visitante 15%
        - Confianza = 60% - 25% = 35 puntos porcentuales
        """
        probs = sorted([prob_home, prob_draw, prob_away], reverse=True)
        return (probs[0] - probs[1]) * 100
    
    def _recommend_bet(self, home_prob: float, away_prob: float, 
                      over_prob: float, under_prob: float,
                      confidence: float) -> tuple[str, float]:
        """
        Recomendación de apuesta basada en probabilidades y confianza.
        
        Reglas:
        - Si confianza < 15: No apostar (mercado poco definido)
        - Si hay valor en 1X2: apostar al resultado
        - Si hay valor en over/under: apostar al total de goles
        """
        threshold = 55  # Umbral mínimo de confianza para stake normal
        
        # Evaluar mercado de resultados (1X2)
        if confidence >= threshold:
            if home_prob > away_prob:
                recommended = "1"
            elif away_prob > home_prob:
                recommended = "2"
            else:
                recommended = "X"
            stake = min(confidence / 10, 10.0)  # Max 10 unidades
        else:
            # Evaluar over/under si 1X2 no tiene confianza
            if over_prob > 55 and over_prob > under_prob:
                recommended = "Over 2.5"
                stake = min(over_prob / 10, 8.0)
            elif under_prob > 55 and under_prob > over_prob:
                recommended = "Under 2.5"
                stake = min(under_prob / 10, 8.0)
            else:
                recommended = "No bet"
                stake = 0.0
        
        return recommended, stake
    
    def predict(self, match: MatchData) -> PredictionResult:
        """Predice resultado del partido usando distribución Poisson."""
        if not self._trained:
            # En MVP: permitimos predicción sin entrenamiento previo
            # En producción: lanzar excepción si no se entrenó
            pass
        
        # 1. Calcular lambdas (goles esperados)
        lambda_home, lambda_away = self._calculate_lambda(match)
        
        # 2. Calcular probabilidades 1X2
        home_win_prob, draw_prob, away_win_prob = self._probability_matrix(
            lambda_home, lambda_away
        )
        
        # 3. Calcular over/under
        over_prob, under_prob = self._calculate_over_under(lambda_home, lambda_away)
        
        # 4. Calcular confianza
        confidence = self._calculate_confidence(home_win_prob, draw_prob, away_win_prob)
        
        # 5. Recomendar apuesta
        recommended, stake = self._recommend_bet(
            home_win_prob, away_win_prob, over_prob, under_prob, confidence
        )
        
        return PredictionResult(
            home_win_prob=round(home_win_prob, 3),
            draw_prob=round(draw_prob, 3),
            away_win_prob=round(away_win_prob, 3),
            over_2_5_prob=round(over_prob, 3),
            under_2_5_prob=round(under_prob, 3),
            confidence=round(confidence, 1),
            recommended_bet=recommended,
            stake=round(stake, 2)
        )
