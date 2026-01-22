"""
Data Contracts for MAATS Gold Research Engine
As defined in MAATS_GOLD_RESEARCH_SPEC.md
"""

from typing import TypedDict, Literal, List
from datetime import datetime


class Candle(TypedDict):
    """Standard candle data structure."""
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class ZoneProposal(TypedDict):
    """Zone proposal data structure as per spec."""
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float  # 1R
    tp2: float  # 2R


class TradeResult(TypedDict):
    """Trade result data structure."""
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float
    tp2: float
    outcome: Literal["TP1_HIT", "TP2_HIT", "SL_HIT", "OPEN"]
    entry_time: datetime
    exit_time: datetime
    candles_to_outcome: int
    max_favorable_excursion: float
    max_adverse_excursion: float


class Statistics(TypedDict):
    """Statistics summary data structure."""
    tp1_hit_rate: float
    tp2_hit_rate: float
    sl_rate: float
    expectancy_ev: float
    session_breakdown: dict
    atr_regime_breakdown: dict
    confluence_breakdown: dict
