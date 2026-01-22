"""
Data Fetching Module
Fetches historical XAUUSD M15 data from MT5
"""

import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


def fetch_xauusd_m15_3y(
    symbol: str = "XAUUSDc",
    years: int = 3,
    end_date: Optional[datetime] = None,
    max_candles: int = 50000
) -> pd.DataFrame:
    """
    Fetch up to 3 years of M15 historical data for XAUUSD.
    
    Note: Actual data availability depends on broker's historical data.
    
    Args:
        symbol: MT5 symbol name (default: XAUUSDc for Exness Cent)
        years: Target years of historical data
        end_date: End date for data fetch (default: now)
        max_candles: Maximum candles to fetch (default: 50000 ~ 1 year)
    
    Returns:
        DataFrame with OHLCV data indexed by time
    """
    print(f"📊 Fetching {symbol} M15 data (up to {max_candles:,} candles)...")

    # Enable symbol in Market Watch (required for data access)
    if not mt5.symbol_select(symbol, True):
        print(f"⚠️ Warning: Could not select symbol {symbol}")
    
    rates = mt5.copy_rates_from_pos(
        symbol,
        mt5.TIMEFRAME_M15,
        0,  # Start from most recent
        max_candles
    )

    if rates is None or len(rates) == 0:
        error = mt5.last_error()
        raise Exception(f"❌ MT5 failed to return historical data. Error: {error}")

    # Convert to DataFrame
    df = pd.DataFrame(rates)
    
    # Convert time from Unix timestamp to datetime
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.set_index('time', inplace=True)
    
    # Rename columns to match spec
    df = df.rename(columns={
        'open': 'open',
        'high': 'high',
        'low': 'low',
        'close': 'close',
        'tick_volume': 'volume'
    })
    
    # Keep only required columns
    df = df[['open', 'high', 'low', 'close', 'volume']]
    
    # Sort by time (oldest first)
    df = df.sort_index()
    
    # Calculate actual date range
    days_of_data = (df.index[-1] - df.index[0]).days

    print(f"✅ Loaded {len(df):,} M15 candles for {symbol}")
    print(f"   Date range: {df.index[0].date()} to {df.index[-1].date()} ({days_of_data} days)")
    
    return df


def fetch_latest_candles(
    symbol: str = "XAUUSDm",
    count: int = 200
) -> pd.DataFrame:
    """
    Fetch the latest N candles for zone proposal.
    
    Args:
        symbol: MT5 symbol name
        count: Number of candles to fetch (default: 200 as per spec)
    
    Returns:
        DataFrame with the latest candles
    """
    rates = mt5.copy_rates_from_pos(
        symbol,
        mt5.TIMEFRAME_M15,
        0,  # Start from current candle
        count
    )

    if rates is None or len(rates) == 0:
        raise Exception(f"❌ Failed to fetch latest candles: {mt5.last_error()}")

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.set_index('time', inplace=True)
    
    df = df.rename(columns={'tick_volume': 'volume'})
    df = df[['open', 'high', 'low', 'close', 'volume']]
    
    return df
