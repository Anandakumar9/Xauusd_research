"""
Zone Proposal Module (Agent-5)
Proposes trading zones based on ICT, Fib, Gann, FVG, S/R, ATR, and session context

Input: last 200 M15 candles
Output: list[ZoneProposal] for BUY and/or SELL
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Literal, TypedDict
from dataclasses import dataclass, asdict
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.features.extractor import extract_all_features, FeatureSet
from engine.features.indicators import FVG, SRLevel


class ZoneProposal(TypedDict):
    """Zone proposal data contract as per spec."""
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float  # 1R
    tp2: float  # 2R


@dataclass
class ZoneProposalExtended:
    """Extended zone proposal with metadata."""
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float
    tp2: float
    risk: float  # R value (abs(entry - stop))
    confluence_score: int  # Number of confluent factors
    confluence_factors: List[str]
    session: str
    atr_regime: str
    created_at: datetime
    
    def to_basic(self) -> ZoneProposal:
        """Convert to basic ZoneProposal."""
        return ZoneProposal(
            direction=self.direction,
            entry=self.entry,
            stop=self.stop,
            tp1=self.tp1,
            tp2=self.tp2
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)


class ZoneAgent:
    """
    AI Zone Proposal Agent
    
    Analyzes market structure and proposes trading zones using:
    - Fibonacci levels
    - Gann levels
    - ICT concepts (liquidity sweep, displacement, FVG)
    - Support/Resistance
    - ATR regime
    - Session context
    """
    
    def __init__(
        self,
        min_confluence: int = 2,
        risk_atr_multiplier: float = 1.5
    ):
        """
        Initialize Zone Agent.
        
        Args:
            min_confluence: Minimum confluence factors for zone proposal
            risk_atr_multiplier: ATR multiplier for stop loss calculation
        """
        self.min_confluence = min_confluence
        self.risk_atr_multiplier = risk_atr_multiplier
    
    def propose_zones(
        self,
        df: pd.DataFrame,
        session: str = None
    ) -> List[ZoneProposalExtended]:
        """
        Propose trading zones based on current market structure.
        
        Args:
            df: DataFrame with last 200 M15 candles (must have 'session' column)
            session: Current session (if not in df)
        
        Returns:
            List of ZoneProposalExtended objects
        """
        if len(df) < 50:
            print("⚠️ Insufficient data for zone proposal (need at least 50 candles)")
            return []
        
        # Extract features
        features = extract_all_features(df)
        
        # Get current market state
        current_price = df['close'].iloc[-1]
        current_atr = features.atr.iloc[-1]
        current_regime = features.atr_regime.iloc[-1]
        current_session = session or df.get('session', pd.Series(['Unknown'])).iloc[-1]
        
        proposals = []
        
        # Analyze for BUY zones
        buy_zones = self._find_buy_zones(df, features, current_price, current_atr)
        for zone in buy_zones:
            zone.session = current_session
            zone.atr_regime = current_regime
            if zone.confluence_score >= self.min_confluence:
                proposals.append(zone)
        
        # Analyze for SELL zones
        sell_zones = self._find_sell_zones(df, features, current_price, current_atr)
        for zone in sell_zones:
            zone.session = current_session
            zone.atr_regime = current_regime
            if zone.confluence_score >= self.min_confluence:
                proposals.append(zone)
        
        # Sort by confluence score
        proposals.sort(key=lambda x: x.confluence_score, reverse=True)
        
        return proposals
    
    def _find_buy_zones(
        self,
        df: pd.DataFrame,
        features: FeatureSet,
        current_price: float,
        current_atr: float
    ) -> List[ZoneProposalExtended]:
        """Find potential BUY zones."""
        zones = []
        
        # Strategy 1: Bullish FVG + Support confluence
        for fvg in features.unfilled_fvgs:
            if fvg.type == 'bullish':
                confluence = ['bullish_fvg']
                entry = fvg.top  # Entry at top of FVG
                
                # Check for S/R confluence
                for sr in features.sr_levels:
                    if sr.type == 'support':
                        if abs(sr.price - entry) / entry < 0.002:  # Within 0.2%
                            confluence.append('support_level')
                            break
                
                # Check for Fib confluence
                for fib_name, fib_price in features.fib_levels.items():
                    if abs(fib_price - entry) / entry < 0.002:
                        confluence.append(f'fib_{fib_name}')
                        break
                
                # Check for displacement before FVG
                if fvg.index > 0:
                    recent_disp = features.displacement.iloc[max(0, fvg.index-5):fvg.index]
                    if (recent_disp == 1).any():
                        confluence.append('bullish_displacement')
                
                if len(confluence) >= 1:
                    stop = fvg.bottom - (current_atr * 0.5)  # Below FVG
                    risk = abs(entry - stop)
                    
                    zones.append(ZoneProposalExtended(
                        direction="BUY",
                        entry=round(entry, 2),
                        stop=round(stop, 2),
                        tp1=round(entry + risk, 2),
                        tp2=round(entry + (2 * risk), 2),
                        risk=round(risk, 2),
                        confluence_score=len(confluence),
                        confluence_factors=confluence,
                        session="",
                        atr_regime="",
                        created_at=datetime.now()
                    ))
        
        # Strategy 2: Support + Fib + Bullish displacement
        for sr in features.sr_levels:
            if sr.type == 'support' and sr.price < current_price:
                confluence = ['support_level']
                entry = sr.price
                
                # Check Fib confluence
                for fib_name, fib_price in features.fib_levels.items():
                    if abs(fib_price - entry) / entry < 0.003:
                        confluence.append(f'fib_{fib_name}')
                        break
                
                # Check Gann confluence
                for gann_name, gann_price in features.gann_levels.items():
                    if 'down' in gann_name and abs(gann_price - entry) / entry < 0.003:
                        confluence.append(f'gann_{gann_name}')
                        break
                
                # Check for recent bullish displacement
                recent_disp = features.displacement.iloc[-10:]
                if (recent_disp == 1).any():
                    confluence.append('recent_bullish_displacement')
                
                if len(confluence) >= 2:
                    stop = entry - (current_atr * self.risk_atr_multiplier)
                    risk = abs(entry - stop)
                    
                    zones.append(ZoneProposalExtended(
                        direction="BUY",
                        entry=round(entry, 2),
                        stop=round(stop, 2),
                        tp1=round(entry + risk, 2),
                        tp2=round(entry + (2 * risk), 2),
                        risk=round(risk, 2),
                        confluence_score=len(confluence),
                        confluence_factors=confluence,
                        session="",
                        atr_regime="",
                        created_at=datetime.now()
                    ))
        
        return zones
    
    def _find_sell_zones(
        self,
        df: pd.DataFrame,
        features: FeatureSet,
        current_price: float,
        current_atr: float
    ) -> List[ZoneProposalExtended]:
        """Find potential SELL zones."""
        zones = []
        
        # Strategy 1: Bearish FVG + Resistance confluence
        for fvg in features.unfilled_fvgs:
            if fvg.type == 'bearish':
                confluence = ['bearish_fvg']
                entry = fvg.bottom  # Entry at bottom of FVG
                
                # Check for S/R confluence
                for sr in features.sr_levels:
                    if sr.type == 'resistance':
                        if abs(sr.price - entry) / entry < 0.002:
                            confluence.append('resistance_level')
                            break
                
                # Check for Fib confluence
                for fib_name, fib_price in features.fib_levels.items():
                    if abs(fib_price - entry) / entry < 0.002:
                        confluence.append(f'fib_{fib_name}')
                        break
                
                # Check for displacement before FVG
                if fvg.index > 0:
                    recent_disp = features.displacement.iloc[max(0, fvg.index-5):fvg.index]
                    if (recent_disp == -1).any():
                        confluence.append('bearish_displacement')
                
                if len(confluence) >= 1:
                    stop = fvg.top + (current_atr * 0.5)  # Above FVG
                    risk = abs(entry - stop)
                    
                    zones.append(ZoneProposalExtended(
                        direction="SELL",
                        entry=round(entry, 2),
                        stop=round(stop, 2),
                        tp1=round(entry - risk, 2),
                        tp2=round(entry - (2 * risk), 2),
                        risk=round(risk, 2),
                        confluence_score=len(confluence),
                        confluence_factors=confluence,
                        session="",
                        atr_regime="",
                        created_at=datetime.now()
                    ))
        
        # Strategy 2: Resistance + Fib + Bearish displacement
        for sr in features.sr_levels:
            if sr.type == 'resistance' and sr.price > current_price:
                confluence = ['resistance_level']
                entry = sr.price
                
                # Check Fib confluence
                for fib_name, fib_price in features.fib_levels.items():
                    if abs(fib_price - entry) / entry < 0.003:
                        confluence.append(f'fib_{fib_name}')
                        break
                
                # Check Gann confluence
                for gann_name, gann_price in features.gann_levels.items():
                    if 'up' in gann_name and abs(gann_price - entry) / entry < 0.003:
                        confluence.append(f'gann_{gann_name}')
                        break
                
                # Check for recent bearish displacement
                recent_disp = features.displacement.iloc[-10:]
                if (recent_disp == -1).any():
                    confluence.append('recent_bearish_displacement')
                
                if len(confluence) >= 2:
                    stop = entry + (current_atr * self.risk_atr_multiplier)
                    risk = abs(entry - stop)
                    
                    zones.append(ZoneProposalExtended(
                        direction="SELL",
                        entry=round(entry, 2),
                        stop=round(stop, 2),
                        tp1=round(entry - risk, 2),
                        tp2=round(entry - (2 * risk), 2),
                        risk=round(risk, 2),
                        confluence_score=len(confluence),
                        confluence_factors=confluence,
                        session="",
                        atr_regime="",
                        created_at=datetime.now()
                    ))
        
        return zones


def propose_zones(
    df: pd.DataFrame,
    min_confluence: int = 2
) -> List[ZoneProposal]:
    """
    Convenience function to propose zones.
    
    Args:
        df: DataFrame with last 200 M15 candles
        min_confluence: Minimum confluence factors
    
    Returns:
        List of basic ZoneProposal objects
    """
    agent = ZoneAgent(min_confluence=min_confluence)
    extended_proposals = agent.propose_zones(df)
    return [p.to_basic() for p in extended_proposals]
