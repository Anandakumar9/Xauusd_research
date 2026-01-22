"""
Technical Indicators Module
Implements Fib, Gann, ATR, FVG, and S/R detection
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class FVG:
    """Fair Value Gap (FVG) data structure."""
    index: int
    time: pd.Timestamp
    type: str  # 'bullish' or 'bearish'
    top: float
    bottom: float
    filled: bool = False


@dataclass
class SRLevel:
    """Support/Resistance level data structure."""
    price: float
    type: str  # 'support' or 'resistance'
    strength: int  # Number of touches
    first_touch: pd.Timestamp
    last_touch: pd.Timestamp


def calculate_atr(
    df: pd.DataFrame,
    period: int = 14
) -> pd.Series:
    """
    Calculate Average True Range (ATR).
    
    Args:
        df: DataFrame with OHLC data
        period: ATR period (default: 14)
    
    Returns:
        Series with ATR values
    """
    high = df['high']
    low = df['low']
    close = df['close']
    
    # Calculate True Range
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    # Calculate ATR using exponential moving average
    atr = true_range.ewm(span=period, adjust=False).mean()
    
    return atr


def classify_atr_regime(
    atr: pd.Series,
    lookback: int = 100
) -> pd.Series:
    """
    Classify ATR into volatility regimes.
    
    Regimes:
        - 'low': ATR < 33rd percentile
        - 'medium': ATR between 33rd and 66th percentile
        - 'high': ATR > 66th percentile
    
    Args:
        atr: ATR series
        lookback: Rolling lookback for percentile calculation
    
    Returns:
        Series with regime labels
    """
    def classify_row(window):
        if len(window) < lookback:
            return 'medium'
        current = window.iloc[-1]
        p33 = window.quantile(0.33)
        p66 = window.quantile(0.66)
        
        if current < p33:
            return 'low'
        elif current > p66:
            return 'high'
        else:
            return 'medium'
    
    regime = atr.rolling(window=lookback, min_periods=1).apply(
        lambda x: ['low', 'medium', 'high'].index(classify_row(x)) if len(x) >= lookback else 1,
        raw=False
    )
    
    # Convert back to labels
    regime_labels = regime.map({0: 'low', 1: 'medium', 2: 'high'})
    
    return regime_labels


def calculate_fib_levels(
    high: float,
    low: float,
    direction: str = 'retracement'
) -> Dict[str, float]:
    """
    Calculate Fibonacci levels.
    
    Args:
        high: Swing high price
        low: Swing low price
        direction: 'retracement' or 'extension'
    
    Returns:
        Dictionary of Fibonacci levels
    """
    diff = high - low
    
    fib_ratios = {
        '0.0': 0.0,
        '0.236': 0.236,
        '0.382': 0.382,
        '0.5': 0.5,
        '0.618': 0.618,
        '0.786': 0.786,
        '1.0': 1.0,
        '1.272': 1.272,
        '1.618': 1.618,
        '2.0': 2.0,
        '2.618': 2.618
    }
    
    levels = {}
    
    if direction == 'retracement':
        # Retracement from high
        for name, ratio in fib_ratios.items():
            levels[f'fib_{name}'] = high - (diff * ratio)
    else:
        # Extension from low
        for name, ratio in fib_ratios.items():
            levels[f'fib_ext_{name}'] = low + (diff * ratio)
    
    return levels


def find_swing_points(
    df: pd.DataFrame,
    left_bars: int = 5,
    right_bars: int = 5
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Find swing highs and swing lows.
    
    Args:
        df: DataFrame with OHLC data
        left_bars: Bars to the left to confirm swing
        right_bars: Bars to the right to confirm swing
    
    Returns:
        Tuple of (swing_highs DataFrame, swing_lows DataFrame)
    """
    highs = df['high'].values
    lows = df['low'].values
    
    swing_highs = []
    swing_lows = []
    
    for i in range(left_bars, len(df) - right_bars):
        # Check for swing high
        is_swing_high = True
        for j in range(i - left_bars, i + right_bars + 1):
            if j != i and highs[j] >= highs[i]:
                is_swing_high = False
                break
        
        if is_swing_high:
            swing_highs.append({
                'time': df.index[i],
                'price': highs[i],
                'index': i
            })
        
        # Check for swing low
        is_swing_low = True
        for j in range(i - left_bars, i + right_bars + 1):
            if j != i and lows[j] <= lows[i]:
                is_swing_low = False
                break
        
        if is_swing_low:
            swing_lows.append({
                'time': df.index[i],
                'price': lows[i],
                'index': i
            })
    
    return pd.DataFrame(swing_highs), pd.DataFrame(swing_lows)


def calculate_gann_levels(
    price: float,
    base_price: Optional[float] = None,
    direction: str = 'both'
) -> Dict[str, float]:
    """
    Calculate Gann levels based on price.
    
    Gann uses geometric angles (1x1, 2x1, etc.) and square root relationships.
    
    Args:
        price: Current price
        base_price: Base price for calculations (default: round number)
        direction: 'up', 'down', or 'both'
    
    Returns:
        Dictionary of Gann levels
    """
    if base_price is None:
        # Use nearest round number as base
        base_price = round(price / 100) * 100
    
    sqrt_price = np.sqrt(price)
    
    gann_increments = [0.125, 0.25, 0.5, 1.0, 2.0]  # Gann fractions
    
    levels = {}
    
    for inc in gann_increments:
        if direction in ['up', 'both']:
            levels[f'gann_up_{inc}'] = (sqrt_price + inc) ** 2
        if direction in ['down', 'both']:
            levels[f'gann_down_{inc}'] = (sqrt_price - inc) ** 2
    
    # Gann cardinal levels (45-degree angles)
    levels['gann_base'] = base_price
    levels['gann_45_up'] = base_price * 1.0625  # 1/16
    levels['gann_45_down'] = base_price * 0.9375
    
    return levels


def detect_fvg(
    df: pd.DataFrame,
    min_gap_pct: float = 0.001
) -> List[FVG]:
    """
    Detect Fair Value Gaps (FVG) - ICT concept.
    
    A bullish FVG occurs when: candle[i-2].high < candle[i].low
    A bearish FVG occurs when: candle[i-2].low > candle[i].high
    
    Args:
        df: DataFrame with OHLC data
        min_gap_pct: Minimum gap size as percentage of price
    
    Returns:
        List of FVG objects
    """
    fvgs = []
    
    for i in range(2, len(df)):
        candle_prev2 = df.iloc[i - 2]
        candle_curr = df.iloc[i]
        
        # Bullish FVG: gap between candle[i-2] high and candle[i] low
        if candle_prev2['high'] < candle_curr['low']:
            gap_size = candle_curr['low'] - candle_prev2['high']
            gap_pct = gap_size / candle_prev2['high']
            
            if gap_pct >= min_gap_pct:
                fvgs.append(FVG(
                    index=i,
                    time=df.index[i],
                    type='bullish',
                    top=candle_curr['low'],
                    bottom=candle_prev2['high']
                ))
        
        # Bearish FVG: gap between candle[i-2] low and candle[i] high
        if candle_prev2['low'] > candle_curr['high']:
            gap_size = candle_prev2['low'] - candle_curr['high']
            gap_pct = gap_size / candle_prev2['low']
            
            if gap_pct >= min_gap_pct:
                fvgs.append(FVG(
                    index=i,
                    time=df.index[i],
                    type='bearish',
                    top=candle_prev2['low'],
                    bottom=candle_curr['high']
                ))
    
    return fvgs


def detect_liquidity_sweep(
    df: pd.DataFrame,
    swing_highs: pd.DataFrame,
    swing_lows: pd.DataFrame,
    lookback: int = 3
) -> pd.DataFrame:
    """
    Detect liquidity sweeps (ICT concept).
    
    A liquidity sweep occurs when price briefly exceeds a swing high/low
    and then reverses.
    
    Args:
        df: DataFrame with OHLC data
        swing_highs: DataFrame of swing highs
        swing_lows: DataFrame of swing lows
        lookback: Candles to check for reversal
    
    Returns:
        DataFrame with liquidity sweep events
    """
    sweeps = []
    
    for i in range(len(df) - lookback):
        current_candle = df.iloc[i]
        
        # Check for sweep of swing highs
        for _, sh in swing_highs.iterrows():
            if sh['index'] < i - 1 and current_candle['high'] > sh['price']:
                # Check if price reversed
                next_candles = df.iloc[i+1:i+lookback+1]
                if all(next_candles['high'] < sh['price']):
                    sweeps.append({
                        'time': df.index[i],
                        'type': 'high_sweep',
                        'level': sh['price'],
                        'sweep_price': current_candle['high']
                    })
                    break
        
        # Check for sweep of swing lows
        for _, sl in swing_lows.iterrows():
            if sl['index'] < i - 1 and current_candle['low'] < sl['price']:
                # Check if price reversed
                next_candles = df.iloc[i+1:i+lookback+1]
                if all(next_candles['low'] > sl['price']):
                    sweeps.append({
                        'time': df.index[i],
                        'type': 'low_sweep',
                        'level': sl['price'],
                        'sweep_price': current_candle['low']
                    })
                    break
    
    return pd.DataFrame(sweeps)


def detect_displacement(
    df: pd.DataFrame,
    atr: pd.Series,
    multiplier: float = 2.0
) -> pd.Series:
    """
    Detect displacement candles (ICT concept).
    
    A displacement is a strong impulsive move, typically > 2x ATR.
    
    Args:
        df: DataFrame with OHLC data
        atr: ATR series
        multiplier: ATR multiplier threshold
    
    Returns:
        Series with displacement signals (1: bullish, -1: bearish, 0: none)
    """
    candle_range = df['high'] - df['low']
    body = abs(df['close'] - df['open'])
    
    # Displacement: large candle with significant body
    is_large = candle_range > (atr * multiplier)
    is_impulsive = body > (candle_range * 0.6)  # Body > 60% of range
    
    bullish = (df['close'] > df['open']) & is_large & is_impulsive
    bearish = (df['close'] < df['open']) & is_large & is_impulsive
    
    displacement = pd.Series(0, index=df.index)
    displacement[bullish] = 1
    displacement[bearish] = -1
    
    return displacement


def detect_support_resistance(
    df: pd.DataFrame,
    lookback: int = 50,
    tolerance: float = 0.001,
    min_touches: int = 2
) -> List[SRLevel]:
    """
    Detect Support and Resistance levels.
    
    Args:
        df: DataFrame with OHLC data
        lookback: Number of candles to analyze
        tolerance: Price tolerance for level clustering (percentage)
        min_touches: Minimum touches to confirm level
    
    Returns:
        List of SRLevel objects
    """
    recent_df = df.tail(lookback)
    
    # Collect potential levels from highs and lows
    levels = []
    
    for i, row in recent_df.iterrows():
        levels.append({'price': row['high'], 'time': i, 'type': 'high'})
        levels.append({'price': row['low'], 'time': i, 'type': 'low'})
    
    # Cluster nearby levels
    clustered = []
    used = set()
    
    for i, level in enumerate(levels):
        if i in used:
            continue
        
        cluster = [level]
        used.add(i)
        
        for j, other in enumerate(levels):
            if j in used:
                continue
            
            pct_diff = abs(level['price'] - other['price']) / level['price']
            if pct_diff <= tolerance:
                cluster.append(other)
                used.add(j)
        
        if len(cluster) >= min_touches:
            avg_price = sum(l['price'] for l in cluster) / len(cluster)
            times = [l['time'] for l in cluster]
            
            # Determine if support or resistance
            highs = sum(1 for l in cluster if l['type'] == 'high')
            lows = sum(1 for l in cluster if l['type'] == 'low')
            sr_type = 'resistance' if highs > lows else 'support'
            
            clustered.append(SRLevel(
                price=avg_price,
                type=sr_type,
                strength=len(cluster),
                first_touch=min(times),
                last_touch=max(times)
            ))
    
    # Sort by strength
    clustered.sort(key=lambda x: x.strength, reverse=True)
    
    return clustered
