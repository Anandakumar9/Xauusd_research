"""
Session Classification Module
Tags each candle with its trading session
"""

import pandas as pd
import pytz
from typing import Literal

SessionType = Literal["Asia", "London", "Overlap_LN_NY", "NewYork", "OffHours"]


def classify_sessions(
    df: pd.DataFrame,
    server_tz: str = 'UTC'
) -> pd.DataFrame:
    """
    Classify each candle by trading session.
    
    Sessions (UTC):
        - Asia: 00:00 - 08:00
        - London: 08:00 - 13:00
        - Overlap_LN_NY: 13:00 - 16:00
        - NewYork: 16:00 - 21:00
        - OffHours: 21:00 - 00:00
    
    Args:
        df: DataFrame with datetime index
        server_tz: Timezone of the server data
    
    Returns:
        DataFrame with 'session' column added
    """
    df = df.copy()
    
    # Ensure index is timezone-aware
    if df.index.tz is None:
        df.index = df.index.tz_localize(server_tz)
    
    # Convert to UTC for consistent session mapping
    df.index = df.index.tz_convert('UTC')
    
    def map_session(ts: pd.Timestamp) -> SessionType:
        """Map a timestamp to its trading session."""
        hour = ts.hour
        
        if 0 <= hour < 8:
            return "Asia"
        elif 8 <= hour < 13:
            return "London"
        elif 13 <= hour < 16:
            return "Overlap_LN_NY"
        elif 16 <= hour < 21:
            return "NewYork"
        else:
            return "OffHours"
    
    df['session'] = df.index.map(map_session)
    
    # Add session statistics
    session_counts = df['session'].value_counts()
    print("📊 Session distribution:")
    for session, count in session_counts.items():
        pct = count / len(df) * 100
        print(f"   {session}: {count:,} candles ({pct:.1f}%)")
    
    return df


def get_session_ranges() -> dict:
    """Get session time ranges in UTC."""
    return {
        "Asia": {"start": 0, "end": 8},
        "London": {"start": 8, "end": 13},
        "Overlap_LN_NY": {"start": 13, "end": 16},
        "NewYork": {"start": 16, "end": 21},
        "OffHours": {"start": 21, "end": 24}
    }
