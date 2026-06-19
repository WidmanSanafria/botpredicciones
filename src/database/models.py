"""
Modelos SQLAlchemy para la base de datos de botPredicciones.
Principio Open/Closed: nuevo modelo de BD = nueva clase con Base heredado.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    String,
    Integer,
    Float,
    DateTime,
    ForeignKey,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    """Base para todos los modelos de la base de datos."""
    pass


class League(Base):
    """Ligas que monitoreamos (Premier, La Liga, etc.)."""
    __tablename__ = "leagues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    api_id: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=True)
    season: Mapped[str] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relaciones
    teams: Mapped[List["Team"]] = relationship(back_populates="league")
    matches: Mapped[List["Match"]] = relationship(back_populates="league")
    stats: Mapped[List["TeamStats"]] = relationship(back_populates="league")


class Team(Base):
    """Equipos de fútbol."""
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    api_id: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=True)
    league_id: Mapped[Optional[int]] = mapped_column(ForeignKey("leagues.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relaciones
    league: Mapped["League"] = relationship(back_populates="teams")
    home_matches: Mapped[List["Match"]] = relationship(
        foreign_keys="Match.home_team_id",
        back_populates="home_team"
    )
    away_matches: Mapped[List["Match"]] = relationship(
        foreign_keys="Match.away_team_id",
        back_populates="away_team"
    )
    stats: Mapped[List["TeamStats"]] = relationship(back_populates="team")


class Match(Base):
    """Partidos (ya jugados o por jugar)."""
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    api_id: Mapped[str] = mapped_column(String(50), unique=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), nullable=False)
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    match_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=True)  # e.g. "FINISHED", "SCHEDULED"
    home_goals: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    away_goals: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    # Relaciones
    league: Mapped["League"] = relationship(back_populates="matches")
    home_team: Mapped["Team"] = relationship(foreign_keys=[home_team_id], back_populates="home_matches")
    away_team: Mapped["Team"] = relationship(foreign_keys=[away_team_id], back_populates="away_matches")
    predictions: Mapped[List["PredictionDB"]] = relationship(back_populates="match")


class PredictionDB(Base):
    """Predicciones generadas por el modelo."""
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. "PoissonModel-V1"
    home_win_prob: Mapped[float] = mapped_column(Float, nullable=False)
    draw_prob: Mapped[float] = mapped_column(Float, nullable=False)
    away_win_prob: Mapped[float] = mapped_column(Float, nullable=False)
    over_2_5_prob: Mapped[float] = mapped_column(Float, nullable=True)
    under_2_5_prob: Mapped[float] = mapped_column(Float, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_bet: Mapped[str] = mapped_column(String(20), nullable=False)
    stake: Mapped[float] = mapped_column(Float, nullable=True)
    result: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # e.g. "WIN", "LOSS", "PENDING"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relación
    match: Mapped["Match"] = relationship(back_populates="predictions")


class TeamStats(Base):
    """Estadísticas históricas por equipo y liga."""
    __tablename__ = "team_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), nullable=False)
    season: Mapped[str] = mapped_column(String(10), nullable=False)
    matches_played: Mapped[int] = mapped_column(Integer, default=0)
    wins: Mapped[int] = mapped_column(Integer, default=0)
    draws: Mapped[int] = mapped_column(Integer, default=0)
    losses: Mapped[int] = mapped_column(Integer, default=0)
    goals_scored: Mapped[int] = mapped_column(Integer, default=0)
    goals_conceded: Mapped[int] = mapped_column(Integer, default=0)
    points: Mapped[int] = mapped_column(Integer, default=0)
    xg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Expected goals
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relaciones
    team: Mapped["Team"] = relationship(back_populates="stats")
    league: Mapped["League"] = relationship(back_populates="stats")
