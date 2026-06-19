"""Clientes para APIs de datos deportivos."""

from __future__ import annotations

import asyncio
import logging
import json
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import aiohttp

logger = logging.getLogger(__name__)

from src.config import settings


# ============================================================================
# Datos de la API
# ============================================================================

@dataclass
class TeamAPI:
    id: int
    name: str


@dataclass
class Fixture:
    id: int
    date: datetime
    status: str  # "NS"=Not Started, "1H", "HT", "2H", "FT", etc.
    league_id: int
    season: int
    home_team: TeamAPI
    away_team: TeamAPI
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None
    round: str = ""


@dataclass
class League:
    id: int
    name: str
    country: str
    type: str  # "League" o "Cup"
    season: int


@dataclass
class TeamStats:
    """Estadísticas de un equipo en una liga/temporada."""
    league_id: int
    season: int
    team_id: int
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0


# ============================================================================
# Caché en disco
# ============================================================================

class Cache:
    """Caché simple en disco para evitar requests repetidos a la API."""

    TTL_HOURS = 6  # Datos cacheados válidos por 6 horas

    def __init__(self, cache_dir: str = "data/cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_to_path(self, key: str) -> Path:
        """Genera ruta de archivo segura para una clave de caché."""
        safe_key = key.replace("/", "_").replace("?", "_").replace("&", "_")
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> Optional[dict]:
        """Obtiene datos de caché si existen y no han expirado."""
        path = self._key_to_path(key)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            cached_at = datetime.fromisoformat(data["_cached_at"])
            if datetime.utcnow() - cached_at < timedelta(hours=self.TTL_HOURS):
                return data["payload"]
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return None

    def set(self, key: str, payload: dict) -> None:
        """Guarda datos en caché."""
        path = self._key_to_path(key)
        data = {
            "_cached_at": datetime.utcnow().isoformat(),
            "payload": payload,
        }
        path.write_text(json.dumps(data, default=str), encoding="utf-8")


# ============================================================================
# Rate Limiter Diario Persistente
# ============================================================================

class DailyRateLimiter:
    """Limitador de requests diarias con persistencia en disco."""
    
    def __init__(self, max_requests: int = 50, state_file: str = "data/rate_limit.json"):
        self.max_requests = max_requests
        self.state_file = Path(state_file)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self._today: Optional[date] = None
        self._count = 0
        self._load_state()
    
    def _load_state(self) -> None:
        """Carga el estado persistente del limitador."""
        if not self.state_file.exists():
            return
        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
            saved_date = datetime.strptime(data["date"], "%Y-%m-%d").date()
            if saved_date == datetime.utcnow().date():
                self._today = saved_date
                self._count = data["count"]
        except (json.JSONDecodeError, KeyError, ValueError):
            pass
    
    def _save_state(self) -> None:
        """Guarda el estado del limitador en disco."""
        data = {
            "date": datetime.utcnow().strftime("%Y-%m-%d"),
            "count": self._count,
            "max": self.max_requests,
        }
        self.state_file.write_text(json.dumps(data), encoding="utf-8")
    
    def check_and_increment(self) -> bool:
        """Verifica si hay requests disponibles e incrementa el contador.
        
        Returns:
            True si está permitido hacer el request, False si se alcanzó el límite.
        """
        today = datetime.utcnow().date()
        if self._today != today:
            self._today = today
            self._count = 0
        
        if self._count >= self.max_requests:
            return False
        
        self._count += 1
        self._save_state()
        return True
    
    @property
    def remaining(self) -> int:
        """Número de requests disponibles para hoy."""
        today = datetime.utcnow().date()
        if self._today != today:
            return self.max_requests
        return max(0, self.max_requests - self._count)


# ============================================================================
# Cliente API-FOOTBALL
# ============================================================================

class FootballAPIClient:
    """
    Cliente async para API-FOOTBALL (api-football.com / api-sports.io).
    
    IMPORTANTE: Free tier = 100 requests/día.
    Siempre usar caché para no desperdiciar requests.
    """

    BASE_URL = "https://v3.football.api-sports.io"
    DAILY_LIMIT = 100  # Free tier

    def __init__(self, api_key: Optional[str] = None, use_cache: bool = True):
        self.api_key = api_key or settings.API_SPORTS_KEY
        self.cache = Cache() if use_cache else None
        self.session: Optional[aiohttp.ClientSession] = None

        # Rate limiter: 50 requests/día (mitad del free tier para seguridad)
        self.rate_limiter = DailyRateLimiter(
            max_requests=50,
            state_file="data/rate_limit.json"
        )

    async def __aenter__(self) -> FootballAPIClient:
        self.session = aiohttp.ClientSession(
            headers={
                "x-apisports-key": self.api_key,
                "Accept": "application/json",
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            self.session = None

    async def _request(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """
        Hace request a la API con caché y rate limiting.
        Retorna dict con la respuesta o {} si hay error.
        """
        if not self.rate_limiter.check_and_increment():
            raise RateLimitExceeded(
                f"Límite diario alcanzado ({self.rate_limiter.max_requests} requests). "
                f"Espera hasta mañana o usa datos en caché."
            )

        cache_key = f"{endpoint}_{json.dumps(params or {}, sort_keys=True)}"

        # Verificar caché
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached

        # Request real
        url = f"{self.BASE_URL}{endpoint}"
        try:
            async with self.session.get(url, params=params or {}) as response:
                data = await response.json()

                # Guardar en caché si fue exitoso
                if self.cache and data.get("errors") == []:
                    self.cache.set(cache_key, data)

                return data
        except aiohttp.ClientError as e:
            return {"errors": [str(e)], "response": []}

    #  Endpoints principales
    # -----------------------------------------------------------------

    async def get_leagues(self, country: Optional[str] = None, season: Optional[int] = None) -> list[League]:
        """Obtiene ligas disponibles."""
        params = {}
        if country:
            params["country"] = country
        if season:
            params["season"] = season

        data = await self._request("/leagues", params)
        leagues = []
        for item in data.get("response", []):
            try:
                leagues.append(League(
                    id=item["league"]["id"],
                    name=item["league"]["name"],
                    country=item["country"]["name"],
                    type=item["league"]["type"],
                    season=item["seasons"][0]["year"],
                ))
            except (KeyError, IndexError):
                continue
        return leagues

    async def get_fixtures(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        league_id: Optional[int] = None,
        season: Optional[str] = None,
        team_id: Optional[int] = None,
        last: Optional[int] = None,  # Últimos N partidos
        next: Optional[int] = None,  # Próximos N partidos
    ) -> list[Fixture]:
        """
        Obtiene fixtures (partidos).
        
        Args:
            date_from/date_to: formato "2025-06-19"
            league_id: filtrar por liga
            season: "2025"
            team_id: partidos de un equipo específico
            last: últimos N partidos jugados
            next: próximos N partidos a jugar
        """
        params = {}
        if date_from:
            params["from"] = date_from
        if date_to:
            params["to"] = date_to
        if league_id:
            params["league"] = league_id
        if season:
            params["season"] = season
        if team_id:
            params["team"] = team_id
        if last:
            params["last"] = last
        if next:
            params["next"] = next

        # Si no hay filtros de fecha/us-specific, usar cache agresivo
        data = await self._request("/fixtures", params)

        fixtures = []
        for item in data.get("response", []):
            try:
                fixture_data = item["fixture"]
                league_data = item["league"]
                teams = item["teams"]
                goals = item["goals"]
                status = fixture_data["status"]

                fixture = Fixture(
                    id=fixture_data["id"],
                    date=datetime.fromisoformat(fixture_data["date"].replace("Z", "+00:00")),
                    status=status["short"],
                    league_id=league_data["id"],
                    season=league_data["season"],
                    home_team=TeamAPI(id=teams["home"]["id"], name=teams["home"]["name"]),
                    away_team=TeamAPI(id=teams["away"]["id"], name=teams["away"]["name"]),
                    home_goals=goals["home"] if goals["home"] is not None else None,
                    away_goals=goals["away"] if goals["away"] is not None else None,
                    round=item.get("league", {}).get("round", ""),
                )
                fixtures.append(fixture)
            except (KeyError, ValueError):
                continue

        return fixtures

    async def get_team_stats(self, team_id: int, league_id: int, season: int) -> Optional[TeamStats]:
        """Obtiene estadísticas de un equipo en una liga/temporada."""
        params = {
            "team": team_id,
            "league": league_id,
            "season": season,
        }
        data = await self._request("/teams/statistics", params)

        try:
            stats_data = data["response"]
            stats = stats_data.get("fixtures", {})
            goals = stats_data.get("goals", {})

            return TeamStats(
                league_id=league_id,
                season=season,
                team_id=team_id,
                played=stats.get("played", {}).get("total", 0),
                wins=stats.get("wins", {}).get("total", 0),
                draws=stats.get("draws", {}).get("total", 0),
                losses=stats.get("loses", {}).get("total", 0),
                goals_for=goals.get("for", {}).get("total", {}).get("total", 0),
                goals_against=goals.get("against", {}).get("total", {}).get("total", 0),
            )
        except (KeyError, IndexError):
            return None


class RateLimitExceeded(Exception):
    """Raised cuando se alcanza el límite diario de la API."""
    pass
