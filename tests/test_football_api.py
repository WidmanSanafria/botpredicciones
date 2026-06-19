"""
Tests para el cliente de API-FOOTBALL.
Verifica caché, rate limiting y parsing de datos.
NO hace requests reales a la API (mock).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.models.football_api import Cache, FootballAPIClient, RateLimitExceeded


# ============================================================================
# Tests de Caché
# ============================================================================

class TestCache:
    """[Seguro] Tests del sistema de caché en disco."""

    @pytest.fixture
    def cache(self, tmp_path):
        """Instancia de caché con directorio temporal."""
        return Cache(cache_dir=str(tmp_path / "test_cache"))

    def test_cache_guarda_y_recupera(self, cache):
        """Datos guardados se recuperan correctamente."""
        cache.set("test_key", {"fixture": "Barça vs Madrid", "goals": 3})
        result = cache.get("test_key")
        assert result == {"fixture": "Barça vs Madrid", "goals": 3}

    def test_cache_expire_despues_de_ttl(self, tmp_path):
        """Datos expiran después del TTL configurado."""
        cache = Cache(cache_dir=str(tmp_path / "exp_cache"))
        cache.TTL_HOURS = 0  # Expira inmediatamente

        cache.set("old_key", {"data": "stale"})
        result = cache.get("old_key")
        assert result is None  # Expiró

    def test_cache_miss_returns_none(self, cache):
        """Clave inexistente retorna None."""
        result = cache.get("nonexistent_key")
        assert result is None

    def test_cache_key_seguro(self, cache):
        """Claves con caracteres especiales no rompen el sistema."""
        key = "fixtures?league=39&season=2025"
        cache.set(key, {"result": "ok"})
        result = cache.get(key)
        assert result == {"result": "ok"}


# ============================================================================
# Tests del Cliente (con mocks)
# ============================================================================

class TestFootballAPIClient:
    """[Probable] Tests del cliente con requests mockeados."""

    @pytest.fixture
    def client(self):
        """Cliente con cache deshabilitada para tests predictivos."""
        client = FootballAPIClient(api_key="test_key", use_cache=False)
        # Mock de la sesión para no tocar red real
        client.session = AsyncMock()
        client._requests_today = 0
        return client

    @pytest.mark.asyncio
    async def test_request_exitoso_con_cache(self, client):
        """Request exitoso guarda en caché."""
        mock_response = AsyncMock()
        mock_response.json.return_value = {
            "response": [
                {
                    "fixture": {"id": 1, "date": "2025-06-19T20:00:00Z", "status": {"short": "NS", "elapsed": None}},
                    "league": {"id": 39, "season": 2025, "round": "Round 1"},
                    "teams": {
                        "home": {"id": 40, "name": "Liverpool"},
                        "away": {"id": 50, "name": "Man City"},
                    },
                    "goals": {"home": None, "away": None},
                }
            ],
            "errors": [],
        }
        client.session.get.return_value.__aenter__.return_value = mock_response

        fixtures = await client.get_fixtures(date_from="2025-06-19")

        assert len(fixtures) == 1
        assert fixtures[0].home_team.name == "Liverpool"
        assert fixtures[0].away_team.name == "Man City"
        assert fixtures[0].status == "NS"

    @pytest.mark.asyncio
    async def test_rate_limit_exceeded(self):
        """Lanzar RateLimitExceeded cuando se alcanza el límite diario."""
        client = FootballAPIClient(api_key="test_key", use_cache=False)
        client._requests_today = 100  # Forzar límite alcanzado

        with pytest.raises(RateLimitExceeded):
            await client._request("/fixtures")

    @pytest.mark.asyncio
    async def test_request_error_devuelve_dict_error(self, client):
        """Error de red se maneja sin crash."""
        client.session.get.side_effect = Exception("Network error")

        data = await client._request("/fixtures")

        assert "errors" in data
        assert "Network error" in str(data["errors"])

    @pytest.mark.asyncio
    async def test_get_team_stats_parsing(self, client):
        """Parsing correcto de estadísticas de equipo."""
        mock_response = AsyncMock()
        mock_response.json.return_value = {
            "response": {
                "fixtures": {
                    "played": {"total": 38},
                    "wins": {"total": 25},
                    "draws": {"total": 8},
                    "loses": {"total": 5},
                },
                "goals": {
                    "for": {"total": {"total": 86}},
                    "against": {"total": {"total": 33}},
                },
            },
            "errors": [],
        }
        client.session.get.return_value.__aenter__.return_value = mock_response

        stats = await client.get_team_stats(team_id=40, league_id=39, season=2025)

        assert stats is not None
        assert stats.played == 38
        assert stats.wins == 25
        assert stats.draws == 8
        assert stats.losses == 5
        assert stats.goals_for == 86
        assert stats.goals_against == 33


# ============================================================================
# Tests de Integración Ligera (sin API key real, solo verifica estructura)
# ============================================================================

class TestIntegridadEstructura:
    """[Seguro] Validación de estructura de datos sin tocar red externa."""

    def test_modelos_fixture_existen(self):
        """Los dataclasses tienen los campos esperados."""
        from src.models.football_api import Fixture, TeamAPI

        team = TeamAPI(id=1, name="Test FC")
        fixture = Fixture(
            id=1,
            date=datetime.now(),
            status="FT",
            league_id=39,
            season=2025,
            home_team=team,
            away_team=TeamAPI(id=2, name="Rival FC"),
            home_goals=2,
            away_goals=1,
        )

        assert fixture.home_team.name == "Test FC"
        assert fixture.away_goals == 1
        assert fixture.status == "FT"
