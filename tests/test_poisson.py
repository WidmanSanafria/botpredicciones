"""
Tests para el modelo Poisson de predicción de fútbol.
Verifica que las probabilidades sumen 1.0 y que el modelo se comporte correctamente.
"""

import pytest
from src.models.match_data import MatchData
from src.models.poisson import PoissonModel


class TestPoissonModel:
    """Tests para el motor de predicciones Poisson."""

    # == Fixtures ==

    @pytest.fixture
    def modelo(self) -> PoissonModel:
        """Instancia fresca del modelo para cada test."""
        return PoissonModel(max_goals=10)

    @pytest.fixture
    def partido_equilibrado(self) -> MatchData:
        """
        Partido entre dos equipos promedio.
        
        Local: mete 1.5, encaja 1.2
        Visitante: mete 1.3, encaja 1.4
        """
        return MatchData(
            home_team="Equipo A",
            away_team="Equipo B",
            league="Premier",
            home_goals_scored_avg=1.5,
            home_goals_conceded_avg=1.2,
            away_goals_scored_avg=1.3,
            away_goals_conceded_avg=1.4,
        )

    @pytest.fixture
    def partido_local_favorito(self) -> MatchData:
        """
        Local claramente superior.
        
        Local: mete 2.5, encaja 0.8
        Visitante: mete 0.9, encaja 1.8
        """
        return MatchData(
            home_team="Barcelona",
            away_team="Alavés",
            league="La Liga",
            home_goals_scored_avg=2.5,
            home_goals_conceded_avg=0.8,
            away_goals_scored_avg=0.9,
            away_goals_conceded_avg=1.8,
        )

    @pytest.fixture
    def partido_visitante_favorito(self) -> MatchData:
        """
        Visitante claramente superior.
        
        Local: mete 0.8, encaja 1.8
        Visitante: mete 2.2, encaja 0.7
        """
        return MatchData(
            home_team="Celta",
            away_team="Real Madrid",
            league="La Liga",
            home_goals_scored_avg=0.8,
            home_goals_conceded_avg=1.8,
            away_goals_scored_avg=2.2,
            away_goals_conceded_avg=0.7,
        )

    # == Tests de Integridad Matemática ==

    def test_probabilidades_1x2_suman_1(self, modelo, partido_equilibrado):
        """
        [Seguro] Las probabilidades de 1X2 deben sumar ~1.0 (truncado en max_goals=10).
        """
        resultado = modelo.predict(partido_equilibrado)
        total = resultado.home_win_prob + resultado.draw_prob + resultado.away_win_prob
        # Nota: con max_goals=10 capturamos ~99.9% de la distribución
        # Tolerancia mayor por truncamiento normal de Poisson discreta
        assert abs(total - 1.0) < 0.005, f"1X2 suma {total}, esperado ≈1.0 ±0.005"

    def test_probabilidades_over_under_suman_1(self, modelo, partido_equilibrado):
        """
        [Seguro] Over/Under deben sumar exactamente 1.0.
        """
        resultado = modelo.predict(partido_equilibrado)
        total = resultado.over_2_5_prob + resultado.under_2_5_prob
        assert abs(total - 1.0) < 0.001, f"Over+Under suma {total}, debería ser 1.0"

    def test_probabilidades_entre_0_y_1(self, modelo, partido_equilibrado):
        """
        [Seguro] Ninguna probabilidad puede ser < 0 o > 1.
        """
        resultado = modelo.predict(partido_equilibrado)
        
        probs = [
            resultado.home_win_prob,
            resultado.draw_prob,
            resultado.away_win_prob,
            resultado.over_2_5_prob,
            resultado.under_2_5_prob,
        ]
        
        for prob in probs:
            assert 0.0 <= prob <= 1.0, f"Probabilidad {prob} fuera de rango [0,1]"

    def test_confianza_entre_0_y_100(self, modelo, partido_equilibrado):
        """
        [Seguro] Confianza debe estar entre 0% y 100%.
        """
        resultado = modelo.predict(partido_equilibrado)
        assert 0.0 <= resultado.confidence <= 100.0

    # == Tests de Escenarios Concretos ==

    def test_local_favorito_tiene_mas_prob_local(self, modelo, partido_local_favorito):
        """
        [Probable] Cuando local es superior,home_win_prob > away_win_prob.
        """
        resultado = modelo.predict(partido_local_favorito)
        assert resultado.home_win_prob > resultado.away_win_prob

    def test_visitante_favorito_tiene_mas_prob_visitante(self, modelo, partido_visitante_favorito):
        """
        [Probable] Cuando visitante es superior, away_win_prob > home_win_prob.
        """
        resultado = modelo.predict(partido_visitante_favorito)
        assert resultado.away_win_prob > resultado.home_win_prob

    def test_equipos_igual_fuerza_local_visitante_iguales(self, modelo):
        """
        [Probable] Equipos con stats idénticas → local y visitante tienen misma prob de ganar.
        El empate es el tercer resultado, no el primero.
        
        Esto es correcto: Poisson simétrico con λ iguales da P(local) ≈ P(visitante).
        """
        partido_igual = MatchData(
            home_team="A",
            away_team="B",
            league="Test",
            home_goals_scored_avg=1.5,
            home_goals_conceded_avg=1.5,
            away_goals_scored_avg=1.5,
            away_goals_conceded_avg=1.5,
        )
        resultado = modelo.predict(partido_igual)
        # Simetría: local y visitante tienen misma probabilidad (±tolerancia)
        assert abs(resultado.home_win_prob - resultado.away_win_prob) < 0.001
        assert resultado.home_win_prob > resultado.draw_prob

    # == Tests de Edge Cases ==

    def test_equipos_sin_historial(self, modelo):
        """
        [Seguro] Equipos con promedio 0 deben retornar algún resultado válido (no crashear).
        """
        partido_vacio = MatchData(
            home_team="Nuevo",
            away_team="Nuevo2",
            league="Test",
            home_goals_scored_avg=0.0,
            home_goals_conceded_avg=0.0,
            away_goals_scored_avg=0.0,
            away_goals_conceded_avg=0.0,
        )
        resultado = modelo.predict(partido_vacio)
        
        # Debe retornar un resultado válido sin crash
        assert resultado is not None
        assert 0.0 <= resultado.home_win_prob <= 1.0

    def test_stake_no_negativo(self, modelo, partido_equilibrado):
        """
        [Seguro] El stake recomendado nunca puede ser negativo.
        """
        resultado = modelo.predict(partido_equilibrado)
        assert resultado.stake >= 0.0

    def test_recomendacion_formato_valido(self, modelo, partido_equilibrado):
        """
        [Seguro] La recomendación debe ser uno de los valores permitidos.
        """
        resultado = modelo.predict(partido_equilibrado)
        opciones_validas = {"1", "X", "2", "Over 2.5", "Under 2.5", "No bet"}
        assert resultado.recommended_bet in opciones_validas


class TestPoissonLambdaCalculation:
    """Tests específicos para el cálculo de λ (goles esperados)."""

    def test_lambda_con_valores_extremos(self):
        """
        [Seguro] λ debe tener un mínimo > 0 para evitar división por cero.
        """
        modelo = PoissonModel()
        partido = MatchData(
            home_team="A", away_team="B", league="Test",
            home_goals_scored_avg=0.0, home_goals_conceded_avg=0.0,
            away_goals_scored_avg=0.0, away_goals_conceded_avg=0.0,
        )
        
        # Usamos reflexión para testear método privado
        lambda_home, lambda_away = modelo._calculate_lambda(partido)
        assert lambda_home >= 0.1
        assert lambda_away >= 0.1

    def test_lambda_local_superior(self):
        """
        [Probable] Local con mejor ataque y defensa → lambda_home > lambda_away.
        """
        modelo = PoissonModel()
        partido = MatchData(
            home_team="Fuerte", away_team="Débil", league="Test",
            home_goals_scored_avg=2.5, home_goals_conceded_avg=0.5,
            away_goals_scored_avg=0.8, away_goals_conceded_avg=1.8,
        )
        lambda_home, lambda_away = modelo._calculate_lambda(partido)
        assert lambda_home > lambda_away
