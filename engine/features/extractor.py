"""
Feature Extraction Module
Extracts all features for zone proposal
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

from .indicators import (
    calculate_atr,
    classify_atr_regime,
    calculate_fib_levels,
    calculate_gann_levels,
    detect_fvg,
    detect_displacement,
    detect_support_resistance,
    find_swing_points,
    detect_liquidity_sweep,
    FVG,
    SRLevel
)


class FeatureSet:
    """Container for all extracted features."""
    
    def __init__(self):
        self.atr: pd.Series = None
        self.atr_regime: pd.Series = None
        self.swing_highs: pd.DataFrame = None
        self.swing_lows: pd.DataFrame = None
        self.fib_levels: Dict[str, float] = {}
        self.gann_levels: Dict[str, float] = {}
        self.fvgs: List[FVG] = []
        self.unfilled_fvgs: List[FVG] = []
        self.displacement: pd.Series = None
        self.sr_levels: List[SRLevel] = []
        self.liquidity_sweeps: pd.DataFrame = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert feature set to dictionary."""
        return {
            'atr_current': self.atr.iloc[-1] if self.atr is not None else None,
            'atr_regime': self.atr_regime.iloc[-1] if self.atr_regime is not None else None,
            'swing_high_count': len(self.swing_highs) if self.swing_highs is not None else 0,
            'swing_low_count': len(self.swing_lows) if self.swing_lows is not None else 0,
            'fib_levels': self.fib_levels,
            'gann_levels': self.gann_levels,
            'fvg_count': len(self.fvgs),
            'unfilled_fvg_count': len(self.unfilled_fvgs),
            'sr_level_count': len(self.sr_levels),
            'recent_displacement': self.displacement.iloc[-10:].sum() if self.displacement is not None else 0
        }


def extract_all_features(
    df: pd.DataFrame,
    atr_period: int = 14,
    swing_bars: int = 5,
    fvg_min_gap: float = 0.001,
    sr_lookback: int = 100
) -> FeatureSet:
    """
    Extract all features from price data.
    
    Args:
        df: DataFrame with OHLC data
        atr_period: ATR calculation period
        swing_bars: Bars for swing point detection
        fvg_min_gap: Minimum FVG gap percentage
        sr_lookback: Lookback for S/R detection
    
    Returns:
        FeatureSet with all extracted features
    """
    features = FeatureSet()
    
    print("🔍 Extracting features...")
    
    # 1. ATR and regime
    print("   - Calculating ATR...")
    features.atr = calculate_atr(df, period=atr_period)
    features.atr_regime = classify_atr_regime(features.atr)
    
    # 2. Swing points
    print("   - Finding swing points...")
    features.swing_highs, features.swing_lows = find_swing_points(
        df, left_bars=swing_bars, right_bars=swing_bars
    )
    
    # 3. Fibonacci levels (from most recent swing)
    print("   - Calculating Fibonacci levels...")
    if len(features.swing_highs) > 0 and len(features.swing_lows) > 0:
        recent_high = features.swing_highs.iloc[-1]['price']
        recent_low = features.swing_lows.iloc[-1]['price']
        features.fib_levels = calculate_fib_levels(recent_high, recent_low)
    
    # 4. Gann levels
    print("   - Calculating Gann levels...")
    current_price = df['close'].iloc[-1]
    features.gann_levels = calculate_gann_levels(current_price)
    
    # 5. Fair Value Gaps
    print("   - Detecting FVGs...")
    features.fvgs = detect_fvg(df, min_gap_pct=fvg_min_gap)
    
    # Check which FVGs are unfilled
    features.unfilled_fvgs = _check_unfilled_fvgs(df, features.fvgs)
    
    # 6. Displacement
    print("   - Detecting displacement candles...")
    features.displacement = detect_displacement(df, features.atr)
    
    # 7. Support/Resistance
    print("   - Detecting S/R levels...")
    features.sr_levels = detect_support_resistance(df, lookback=sr_lookback)
    
    # 8. Liquidity sweeps
    print("   - Detecting liquidity sweeps...")
    features.liquidity_sweeps = detect_liquidity_sweep(
        df, features.swing_highs, features.swing_lows
    )
    
    print("✅ Feature extraction complete")
    _print_feature_summary(features)
    
    return features


def _check_unfilled_fvgs(df: pd.DataFrame, fvgs: List[FVG]) -> List[FVG]:
    """Check which FVGs have not been filled by subsequent price action."""
    unfilled = []
    
    for fvg in fvgs:
        filled = False
        
        # Check candles after the FVG
        for i in range(fvg.index + 1, len(df)):
            candle = df.iloc[i]
            
            if fvg.type == 'bullish':
                # Bullish FVG filled if price trades down into it
                if candle['low'] <= fvg.bottom:
                    filled = True
                    break
            else:
                # Bearish FVG filled if price trades up into it
                if candle['high'] >= fvg.top:
                    filled = True
                    break
        
        if not filled:
            fvg.filled = False
            unfilled.append(fvg)
    
    return unfilled


def _print_feature_summary(features: FeatureSet) -> None:
    """Print summary of extracted features."""
    print("\n📊 Feature Summary:")
    print(f"   ATR (current): {features.atr.iloc[-1]:.2f}")
    print(f"   ATR Regime: {features.atr_regime.iloc[-1]}")
    print(f"   Swing Highs: {len(features.swing_highs)}")
    print(f"   Swing Lows: {len(features.swing_lows)}")
    print(f"   FVGs: {len(features.fvgs)} (unfilled: {len(features.unfilled_fvgs)})")
    print(f"   S/R Levels: {len(features.sr_levels)}")
    
    if len(features.sr_levels) > 0:
        print("\n   Top S/R Levels:")
        for sr in features.sr_levels[:5]:
            print(f"      {sr.type}: {sr.price:.2f} (strength: {sr.strength})")


def add_features_to_dataframe(
    df: pd.DataFrame,
    features: FeatureSet
) -> pd.DataFrame:
    """
    Add feature columns to the DataFrame.
    
    Args:
        df: Original DataFrame
        features: Extracted features
    
    Returns:
        DataFrame with feature columns added
    """
    df = df.copy()
    
    # Add ATR
    df['atr'] = features.atr
    df['atr_regime'] = features.atr_regime
    
    # Add displacement
    df['displacement'] = features.displacement
    
    # Mark swing points
    df['is_swing_high'] = False
    df['is_swing_low'] = False
    
    if len(features.swing_highs) > 0:
        df.loc[features.swing_highs['time'], 'is_swing_high'] = True
    
    if len(features.swing_lows) > 0:
        df.loc[features.swing_lows['time'], 'is_swing_low'] = True
    
    return df
