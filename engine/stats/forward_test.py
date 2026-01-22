"""
Forward Testing Module
Deterministic forward testing of zone proposals
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Literal
from dataclasses import dataclass, asdict, field
from datetime import datetime
from enum import Enum

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TradeOutcome(Enum):
    """Possible trade outcomes."""
    TP1_HIT = "TP1_HIT"
    TP2_HIT = "TP2_HIT"
    SL_HIT = "SL_HIT"
    OPEN = "OPEN"
    ADJUSTED = "ADJUSTED"  # SL/TP adjusted due to new zone


@dataclass
class TradeResult:
    """Result of a forward-tested trade."""
    # Zone info
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float
    tp2: float
    risk: float
    
    # Test results
    outcome: TradeOutcome
    entry_time: datetime
    exit_time: Optional[datetime]
    exit_price: Optional[float]
    
    # Performance metrics
    candles_to_tp1: Optional[int] = None
    candles_to_tp2: Optional[int] = None
    candles_to_sl: Optional[int] = None
    max_favorable_excursion: float = 0.0  # Max profit during trade
    max_adverse_excursion: float = 0.0    # Max drawdown during trade
    
    # Context
    session: str = ""
    atr_regime: str = ""
    confluence_factors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        result = asdict(self)
        result['outcome'] = self.outcome.value
        return result
    
    @property
    def r_multiple(self) -> Optional[float]:
        """Calculate R-multiple of the trade."""
        if self.exit_price is None or self.risk == 0:
            return None
        
        if self.direction == "BUY":
            return (self.exit_price - self.entry) / self.risk
        else:
            return (self.entry - self.exit_price) / self.risk


class ForwardTester:
    """
    Forward tests zone proposals against historical data.
    
    For each proposal:
    - R = abs(entry - stop)
    - TP1 = entry + 1*R (buy) or entry - 1*R (sell)
    - TP2 = entry + 2*R (buy) or entry - 2*R (sell)
    - Track candle-by-candle until TP1/TP2/SL hit
    - Log outcome, time-to-hit, max excursion
    """
    
    def __init__(
        self,
        max_candles: int = 200,
        partial_close_at_tp1: bool = True
    ):
        """
        Initialize Forward Tester.
        
        Args:
            max_candles: Maximum candles to hold a position
            partial_close_at_tp1: Whether to track partial close at TP1
        """
        self.max_candles = max_candles
        self.partial_close_at_tp1 = partial_close_at_tp1
    
    def test_zone(
        self,
        zone: Dict,
        df: pd.DataFrame,
        entry_index: int
    ) -> TradeResult:
        """
        Forward test a single zone proposal.
        
        Args:
            zone: Zone proposal dict with direction, entry, stop, tp1, tp2
            df: DataFrame with price data
            entry_index: Index in df where zone was proposed
        
        Returns:
            TradeResult with test outcome
        """
        direction = zone['direction']
        entry = zone['entry']
        stop = zone['stop']
        tp1 = zone['tp1']
        tp2 = zone['tp2']
        risk = abs(entry - stop)
        
        # Initialize result
        result = TradeResult(
            direction=direction,
            entry=entry,
            stop=stop,
            tp1=tp1,
            tp2=tp2,
            risk=risk,
            outcome=TradeOutcome.OPEN,
            entry_time=df.index[entry_index],
            exit_time=None,
            exit_price=None,
            session=zone.get('session', ''),
            atr_regime=zone.get('atr_regime', ''),
            confluence_factors=zone.get('confluence_factors', [])
        )
        
        tp1_hit = False
        candles_elapsed = 0
        
        # Track excursions
        max_favorable = 0.0
        max_adverse = 0.0
        
        # Iterate through subsequent candles
        for i in range(entry_index + 1, min(entry_index + self.max_candles + 1, len(df))):
            candle = df.iloc[i]
            candles_elapsed += 1
            
            high = candle['high']
            low = candle['low']
            
            # Calculate excursions
            if direction == "BUY":
                favorable = high - entry
                adverse = entry - low
            else:
                favorable = entry - low
                adverse = high - entry
            
            max_favorable = max(max_favorable, favorable)
            max_adverse = max(max_adverse, adverse)
            
            # Check for hits
            if direction == "BUY":
                # Check stop loss first (worst case)
                if low <= stop:
                    result.outcome = TradeOutcome.SL_HIT
                    result.exit_time = df.index[i]
                    result.exit_price = stop
                    result.candles_to_sl = candles_elapsed
                    break
                
                # Check TP1
                if not tp1_hit and high >= tp1:
                    tp1_hit = True
                    result.candles_to_tp1 = candles_elapsed
                    
                    if not self.partial_close_at_tp1:
                        result.outcome = TradeOutcome.TP1_HIT
                        result.exit_time = df.index[i]
                        result.exit_price = tp1
                        break
                
                # Check TP2
                if high >= tp2:
                    result.outcome = TradeOutcome.TP2_HIT
                    result.exit_time = df.index[i]
                    result.exit_price = tp2
                    result.candles_to_tp2 = candles_elapsed
                    break
            
            else:  # SELL
                # Check stop loss first
                if high >= stop:
                    result.outcome = TradeOutcome.SL_HIT
                    result.exit_time = df.index[i]
                    result.exit_price = stop
                    result.candles_to_sl = candles_elapsed
                    break
                
                # Check TP1
                if not tp1_hit and low <= tp1:
                    tp1_hit = True
                    result.candles_to_tp1 = candles_elapsed
                    
                    if not self.partial_close_at_tp1:
                        result.outcome = TradeOutcome.TP1_HIT
                        result.exit_time = df.index[i]
                        result.exit_price = tp1
                        break
                
                # Check TP2
                if low <= tp2:
                    result.outcome = TradeOutcome.TP2_HIT
                    result.exit_time = df.index[i]
                    result.exit_price = tp2
                    result.candles_to_tp2 = candles_elapsed
                    break
        
        # If TP1 hit but not TP2, mark as TP1_HIT
        if result.outcome == TradeOutcome.OPEN and tp1_hit:
            result.outcome = TradeOutcome.TP1_HIT
            result.exit_price = tp1
        
        result.max_favorable_excursion = max_favorable
        result.max_adverse_excursion = max_adverse
        
        return result
    
    def test_all_zones(
        self,
        zones: List[Dict],
        df: pd.DataFrame,
        zone_times: List[datetime]
    ) -> List[TradeResult]:
        """
        Forward test multiple zone proposals.
        
        Args:
            zones: List of zone proposals
            df: DataFrame with price data
            zone_times: Timestamps when each zone was proposed
        
        Returns:
            List of TradeResult objects
        """
        results = []
        
        for zone, zone_time in zip(zones, zone_times):
            # Find entry index
            try:
                entry_index = df.index.get_loc(zone_time)
            except KeyError:
                # Find nearest index
                entry_index = df.index.searchsorted(zone_time)
            
            if entry_index < len(df) - 1:
                result = self.test_zone(zone, df, entry_index)
                results.append(result)
        
        return results


def run_forward_test(
    df: pd.DataFrame,
    zones: List[Dict],
    zone_indices: List[int]
) -> pd.DataFrame:
    """
    Convenience function to run forward test and return results as DataFrame.
    
    Args:
        df: Price data
        zones: Zone proposals
        zone_indices: Indices where zones were proposed
    
    Returns:
        DataFrame with test results
    """
    tester = ForwardTester()
    results = []
    
    for zone, idx in zip(zones, zone_indices):
        result = tester.test_zone(zone, df, idx)
        results.append(result.to_dict())
    
    return pd.DataFrame(results)
