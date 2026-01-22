"""
Statistics Module
Computes performance statistics for forward test results
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict

from .forward_test import TradeResult, TradeOutcome


@dataclass
class StatisticsReport:
    """Comprehensive statistics report."""
    
    # Overall statistics
    total_trades: int
    tp1_hits: int
    tp2_hits: int
    sl_hits: int
    open_trades: int
    
    # Rates
    tp1_rate: float
    tp2_rate: float
    sl_rate: float
    win_rate: float  # TP1 or TP2
    
    # Expectancy
    expectancy_ev: float
    avg_r_multiple: float
    
    # Timing
    avg_candles_to_tp1: Optional[float]
    avg_candles_to_tp2: Optional[float]
    avg_candles_to_sl: Optional[float]
    
    # Excursions
    avg_max_favorable_excursion: float
    avg_max_adverse_excursion: float
    
    # Breakdowns
    session_breakdown: Dict[str, Dict]
    atr_regime_breakdown: Dict[str, Dict]
    confluence_breakdown: Dict[str, Dict]
    direction_breakdown: Dict[str, Dict]
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)
    
    def print_report(self) -> None:
        """Print formatted statistics report."""
        print("\n" + "="*60)
        print("📊 FORWARD TEST STATISTICS REPORT")
        print("="*60)
        
        print(f"\n📈 OVERALL PERFORMANCE")
        print(f"   Total Trades: {self.total_trades}")
        print(f"   TP1 Hits: {self.tp1_hits} ({self.tp1_rate:.1%})")
        print(f"   TP2 Hits: {self.tp2_hits} ({self.tp2_rate:.1%})")
        print(f"   SL Hits: {self.sl_hits} ({self.sl_rate:.1%})")
        print(f"   Win Rate: {self.win_rate:.1%}")
        
        print(f"\n💰 EXPECTANCY")
        print(f"   Expected Value (EV): {self.expectancy_ev:.2f}R")
        print(f"   Average R-Multiple: {self.avg_r_multiple:.2f}R")
        
        print(f"\n⏱️ TIMING (Average Candles)")
        if self.avg_candles_to_tp1:
            print(f"   To TP1: {self.avg_candles_to_tp1:.1f}")
        if self.avg_candles_to_tp2:
            print(f"   To TP2: {self.avg_candles_to_tp2:.1f}")
        if self.avg_candles_to_sl:
            print(f"   To SL: {self.avg_candles_to_sl:.1f}")
        
        print(f"\n📊 EXCURSIONS")
        print(f"   Avg Max Favorable: {self.avg_max_favorable_excursion:.2f}")
        print(f"   Avg Max Adverse: {self.avg_max_adverse_excursion:.2f}")
        
        print(f"\n🌍 SESSION BREAKDOWN")
        for session, stats in self.session_breakdown.items():
            print(f"   {session}: {stats['count']} trades, "
                  f"Win Rate: {stats['win_rate']:.1%}, "
                  f"EV: {stats['ev']:.2f}R")
        
        print(f"\n📈 ATR REGIME BREAKDOWN")
        for regime, stats in self.atr_regime_breakdown.items():
            print(f"   {regime}: {stats['count']} trades, "
                  f"Win Rate: {stats['win_rate']:.1%}, "
                  f"EV: {stats['ev']:.2f}R")
        
        print(f"\n🎯 DIRECTION BREAKDOWN")
        for direction, stats in self.direction_breakdown.items():
            print(f"   {direction}: {stats['count']} trades, "
                  f"Win Rate: {stats['win_rate']:.1%}, "
                  f"EV: {stats['ev']:.2f}R")
        
        print(f"\n🔗 TOP CONFLUENCE FACTORS")
        sorted_conf = sorted(
            self.confluence_breakdown.items(),
            key=lambda x: x[1].get('ev', 0),
            reverse=True
        )[:5]
        for factor, stats in sorted_conf:
            print(f"   {factor}: {stats['count']} trades, "
                  f"Win Rate: {stats['win_rate']:.1%}, "
                  f"EV: {stats['ev']:.2f}R")
        
        print("\n" + "="*60)


def compute_statistics(results: List[TradeResult]) -> StatisticsReport:
    """
    Compute comprehensive statistics from forward test results.
    
    Args:
        results: List of TradeResult objects
    
    Returns:
        StatisticsReport with all statistics
    """
    if not results:
        return _empty_report()
    
    # Count outcomes
    total = len(results)
    tp1_hits = sum(1 for r in results if r.outcome == TradeOutcome.TP1_HIT)
    tp2_hits = sum(1 for r in results if r.outcome == TradeOutcome.TP2_HIT)
    sl_hits = sum(1 for r in results if r.outcome == TradeOutcome.SL_HIT)
    open_trades = sum(1 for r in results if r.outcome == TradeOutcome.OPEN)
    
    # Calculate rates
    closed_trades = total - open_trades
    if closed_trades > 0:
        tp1_rate = tp1_hits / closed_trades
        tp2_rate = tp2_hits / closed_trades
        sl_rate = sl_hits / closed_trades
        win_rate = (tp1_hits + tp2_hits) / closed_trades
    else:
        tp1_rate = tp2_rate = sl_rate = win_rate = 0.0
    
    # Calculate expectancy
    # TP1 = 1R, TP2 = 2R, SL = -1R
    if closed_trades > 0:
        total_r = (tp1_hits * 1) + (tp2_hits * 2) + (sl_hits * -1)
        expectancy_ev = total_r / closed_trades
        
        r_multiples = [r.r_multiple for r in results if r.r_multiple is not None]
        avg_r_multiple = np.mean(r_multiples) if r_multiples else 0.0
    else:
        expectancy_ev = 0.0
        avg_r_multiple = 0.0
    
    # Calculate timing averages
    tp1_candles = [r.candles_to_tp1 for r in results if r.candles_to_tp1 is not None]
    tp2_candles = [r.candles_to_tp2 for r in results if r.candles_to_tp2 is not None]
    sl_candles = [r.candles_to_sl for r in results if r.candles_to_sl is not None]
    
    avg_candles_to_tp1 = np.mean(tp1_candles) if tp1_candles else None
    avg_candles_to_tp2 = np.mean(tp2_candles) if tp2_candles else None
    avg_candles_to_sl = np.mean(sl_candles) if sl_candles else None
    
    # Calculate excursion averages
    avg_max_favorable = np.mean([r.max_favorable_excursion for r in results])
    avg_max_adverse = np.mean([r.max_adverse_excursion for r in results])
    
    # Compute breakdowns
    session_breakdown = _compute_breakdown(results, 'session')
    atr_regime_breakdown = _compute_breakdown(results, 'atr_regime')
    direction_breakdown = _compute_breakdown(results, 'direction')
    confluence_breakdown = _compute_confluence_breakdown(results)
    
    return StatisticsReport(
        total_trades=total,
        tp1_hits=tp1_hits,
        tp2_hits=tp2_hits,
        sl_hits=sl_hits,
        open_trades=open_trades,
        tp1_rate=tp1_rate,
        tp2_rate=tp2_rate,
        sl_rate=sl_rate,
        win_rate=win_rate,
        expectancy_ev=expectancy_ev,
        avg_r_multiple=avg_r_multiple,
        avg_candles_to_tp1=avg_candles_to_tp1,
        avg_candles_to_tp2=avg_candles_to_tp2,
        avg_candles_to_sl=avg_candles_to_sl,
        avg_max_favorable_excursion=avg_max_favorable,
        avg_max_adverse_excursion=avg_max_adverse,
        session_breakdown=session_breakdown,
        atr_regime_breakdown=atr_regime_breakdown,
        confluence_breakdown=confluence_breakdown,
        direction_breakdown=direction_breakdown
    )


def _compute_breakdown(results: List[TradeResult], field: str) -> Dict[str, Dict]:
    """Compute statistics breakdown by a field."""
    groups = defaultdict(list)
    
    for r in results:
        key = getattr(r, field, 'Unknown')
        if key:
            groups[key].append(r)
    
    breakdown = {}
    for key, group_results in groups.items():
        closed = [r for r in group_results if r.outcome != TradeOutcome.OPEN]
        wins = [r for r in closed if r.outcome in [TradeOutcome.TP1_HIT, TradeOutcome.TP2_HIT]]
        
        if closed:
            tp1 = sum(1 for r in closed if r.outcome == TradeOutcome.TP1_HIT)
            tp2 = sum(1 for r in closed if r.outcome == TradeOutcome.TP2_HIT)
            sl = sum(1 for r in closed if r.outcome == TradeOutcome.SL_HIT)
            total_r = (tp1 * 1) + (tp2 * 2) + (sl * -1)
            ev = total_r / len(closed)
            win_rate = len(wins) / len(closed)
        else:
            ev = 0.0
            win_rate = 0.0
        
        breakdown[key] = {
            'count': len(group_results),
            'wins': len(wins),
            'win_rate': win_rate,
            'ev': ev
        }
    
    return breakdown


def _compute_confluence_breakdown(results: List[TradeResult]) -> Dict[str, Dict]:
    """Compute statistics breakdown by confluence factors."""
    factor_results = defaultdict(list)
    
    for r in results:
        for factor in r.confluence_factors:
            factor_results[factor].append(r)
    
    breakdown = {}
    for factor, group_results in factor_results.items():
        closed = [r for r in group_results if r.outcome != TradeOutcome.OPEN]
        wins = [r for r in closed if r.outcome in [TradeOutcome.TP1_HIT, TradeOutcome.TP2_HIT]]
        
        if closed:
            tp1 = sum(1 for r in closed if r.outcome == TradeOutcome.TP1_HIT)
            tp2 = sum(1 for r in closed if r.outcome == TradeOutcome.TP2_HIT)
            sl = sum(1 for r in closed if r.outcome == TradeOutcome.SL_HIT)
            total_r = (tp1 * 1) + (tp2 * 2) + (sl * -1)
            ev = total_r / len(closed)
            win_rate = len(wins) / len(closed)
        else:
            ev = 0.0
            win_rate = 0.0
        
        breakdown[factor] = {
            'count': len(group_results),
            'wins': len(wins),
            'win_rate': win_rate,
            'ev': ev
        }
    
    return breakdown


def _empty_report() -> StatisticsReport:
    """Return an empty statistics report."""
    return StatisticsReport(
        total_trades=0,
        tp1_hits=0,
        tp2_hits=0,
        sl_hits=0,
        open_trades=0,
        tp1_rate=0.0,
        tp2_rate=0.0,
        sl_rate=0.0,
        win_rate=0.0,
        expectancy_ev=0.0,
        avg_r_multiple=0.0,
        avg_candles_to_tp1=None,
        avg_candles_to_tp2=None,
        avg_candles_to_sl=None,
        avg_max_favorable_excursion=0.0,
        avg_max_adverse_excursion=0.0,
        session_breakdown={},
        atr_regime_breakdown={},
        confluence_breakdown={},
        direction_breakdown={}
    )


def results_to_dataframe(results: List[TradeResult]) -> pd.DataFrame:
    """Convert list of TradeResults to DataFrame."""
    return pd.DataFrame([r.to_dict() for r in results])
