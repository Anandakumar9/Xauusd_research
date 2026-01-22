"""
Visualization Module
Charts and plots for research analysis
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
import seaborn as sns
from typing import List, Dict, Optional
from datetime import datetime

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


def plot_price_with_zones(
    df: pd.DataFrame,
    zones: List[Dict] = None,
    title: str = "XAUUSD M15 Price with Trading Zones",
    figsize: tuple = (16, 10),
    show_sessions: bool = True,
    save_path: Optional[str] = None
) -> plt.Figure:
    """
    Plot price chart with trading zones highlighted.
    
    Args:
        df: DataFrame with OHLC data
        zones: List of zone proposals
        title: Chart title
        figsize: Figure size
        show_sessions: Whether to shade session backgrounds
        save_path: Path to save figure
    
    Returns:
        matplotlib Figure
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Plot candlesticks (simplified as line for large datasets)
    if len(df) > 500:
        ax.plot(df.index, df['close'], linewidth=0.5, alpha=0.8, color='blue')
    else:
        # Full candlestick plot
        for i, (idx, row) in enumerate(df.iterrows()):
            color = 'green' if row['close'] >= row['open'] else 'red'
            ax.plot([idx, idx], [row['low'], row['high']], color=color, linewidth=0.5)
            ax.plot([idx, idx], [row['open'], row['close']], color=color, linewidth=2)
    
    # Shade sessions
    if show_sessions and 'session' in df.columns:
        session_colors = {
            'Asia': '#E8F5E9',
            'London': '#E3F2FD',
            'Overlap_LN_NY': '#FFF3E0',
            'NewYork': '#FCE4EC',
            'OffHours': '#F5F5F5'
        }
        
        current_session = None
        session_start = None
        
        for idx, row in df.iterrows():
            if row['session'] != current_session:
                if current_session is not None:
                    ax.axvspan(session_start, idx, 
                              alpha=0.2, color=session_colors.get(current_session, '#FFFFFF'))
                current_session = row['session']
                session_start = idx
    
    # Plot zones
    if zones:
        for zone in zones:
            color = 'green' if zone['direction'] == 'BUY' else 'red'
            alpha = 0.3
            
            # Entry zone
            ax.axhline(y=zone['entry'], color=color, linestyle='-', linewidth=1, alpha=0.7)
            
            # Stop loss
            ax.axhline(y=zone['stop'], color='red', linestyle='--', linewidth=0.8, alpha=0.5)
            
            # Take profits
            ax.axhline(y=zone['tp1'], color='green', linestyle=':', linewidth=0.8, alpha=0.5)
            ax.axhline(y=zone['tp2'], color='green', linestyle=':', linewidth=0.8, alpha=0.5)
            
            # Zone rectangle
            if zone['direction'] == 'BUY':
                rect = Rectangle(
                    (df.index[0], zone['stop']),
                    df.index[-1] - df.index[0],
                    zone['entry'] - zone['stop'],
                    linewidth=1, edgecolor=color, facecolor=color, alpha=0.1
                )
            else:
                rect = Rectangle(
                    (df.index[0], zone['entry']),
                    df.index[-1] - df.index[0],
                    zone['stop'] - zone['entry'],
                    linewidth=1, edgecolor=color, facecolor=color, alpha=0.1
                )
            ax.add_patch(rect)
    
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel('Time')
    ax.set_ylabel('Price')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📊 Chart saved to {save_path}")
    
    return fig


def plot_session_performance(
    stats: Dict[str, Dict],
    title: str = "Performance by Session",
    figsize: tuple = (12, 6),
    save_path: Optional[str] = None
) -> plt.Figure:
    """
    Plot performance breakdown by trading session.
    
    Args:
        stats: Session breakdown dictionary from StatisticsReport
        title: Chart title
        figsize: Figure size
        save_path: Path to save figure
    
    Returns:
        matplotlib Figure
    """
    fig, axes = plt.subplots(1, 2, figsize=figsize)
    
    sessions = list(stats.keys())
    win_rates = [stats[s]['win_rate'] * 100 for s in sessions]
    evs = [stats[s]['ev'] for s in sessions]
    counts = [stats[s]['count'] for s in sessions]
    
    colors = sns.color_palette("husl", len(sessions))
    
    # Win rate bar chart
    ax1 = axes[0]
    bars1 = ax1.bar(sessions, win_rates, color=colors)
    ax1.set_ylabel('Win Rate (%)')
    ax1.set_title('Win Rate by Session')
    ax1.set_ylim(0, 100)
    ax1.axhline(y=50, color='gray', linestyle='--', alpha=0.5)
    
    # Add count labels
    for bar, count in zip(bars1, counts):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                f'n={count}', ha='center', va='bottom', fontsize=9)
    
    # Expectancy bar chart
    ax2 = axes[1]
    bars2 = ax2.bar(sessions, evs, color=colors)
    ax2.set_ylabel('Expected Value (R)')
    ax2.set_title('Expectancy by Session')
    ax2.axhline(y=0, color='gray', linestyle='-', alpha=0.5)
    
    # Color positive/negative
    for bar, ev in zip(bars2, evs):
        bar.set_color('green' if ev > 0 else 'red')
        bar.set_alpha(0.7)
    
    plt.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📊 Chart saved to {save_path}")
    
    return fig


def plot_equity_curve(
    results: List[Dict],
    initial_balance: float = 10000,
    risk_per_trade: float = 100,
    title: str = "Forward Test Equity Curve",
    figsize: tuple = (14, 7),
    save_path: Optional[str] = None
) -> plt.Figure:
    """
    Plot equity curve from forward test results.
    
    Args:
        results: List of trade result dictionaries
        initial_balance: Starting balance
        risk_per_trade: Dollar risk per trade
        title: Chart title
        figsize: Figure size
        save_path: Path to save figure
    
    Returns:
        matplotlib Figure
    """
    fig, axes = plt.subplots(2, 1, figsize=figsize, height_ratios=[3, 1])
    
    # Calculate equity curve
    equity = [initial_balance]
    drawdown = [0]
    peak = initial_balance
    
    for r in results:
        outcome = r.get('outcome', '')
        
        if outcome == 'TP1_HIT':
            pnl = risk_per_trade * 1  # 1R
        elif outcome == 'TP2_HIT':
            pnl = risk_per_trade * 2  # 2R
        elif outcome == 'SL_HIT':
            pnl = risk_per_trade * -1  # -1R
        else:
            pnl = 0
        
        new_equity = equity[-1] + pnl
        equity.append(new_equity)
        
        peak = max(peak, new_equity)
        dd = (peak - new_equity) / peak * 100
        drawdown.append(dd)
    
    # Plot equity curve
    ax1 = axes[0]
    ax1.plot(equity, linewidth=1.5, color='blue')
    ax1.fill_between(range(len(equity)), initial_balance, equity, 
                     where=[e > initial_balance for e in equity], 
                     alpha=0.3, color='green')
    ax1.fill_between(range(len(equity)), initial_balance, equity,
                     where=[e <= initial_balance for e in equity],
                     alpha=0.3, color='red')
    ax1.axhline(y=initial_balance, color='gray', linestyle='--', alpha=0.5)
    ax1.set_ylabel('Equity ($)')
    ax1.set_title(title, fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    # Add statistics annotation
    final_equity = equity[-1]
    total_return = (final_equity - initial_balance) / initial_balance * 100
    max_dd = max(drawdown)
    
    stats_text = f'Final: ${final_equity:,.0f}\nReturn: {total_return:+.1f}%\nMax DD: {max_dd:.1f}%'
    ax1.annotate(stats_text, xy=(0.02, 0.98), xycoords='axes fraction',
                fontsize=10, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    # Plot drawdown
    ax2 = axes[1]
    ax2.fill_between(range(len(drawdown)), 0, drawdown, alpha=0.5, color='red')
    ax2.set_ylabel('Drawdown (%)')
    ax2.set_xlabel('Trade #')
    ax2.set_ylim(max(drawdown) * 1.1, 0)
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📊 Chart saved to {save_path}")
    
    return fig


def plot_confluence_heatmap(
    confluence_stats: Dict[str, Dict],
    title: str = "Confluence Factor Performance",
    figsize: tuple = (12, 8),
    save_path: Optional[str] = None
) -> plt.Figure:
    """
    Plot heatmap of confluence factor performance.
    
    Args:
        confluence_stats: Confluence breakdown from StatisticsReport
        title: Chart title
        figsize: Figure size
        save_path: Path to save figure
    
    Returns:
        matplotlib Figure
    """
    if not confluence_stats:
        print("⚠️ No confluence data to plot")
        return None
    
    fig, ax = plt.subplots(figsize=figsize)
    
    # Prepare data
    factors = list(confluence_stats.keys())
    metrics = ['count', 'win_rate', 'ev']
    
    data = []
    for factor in factors:
        row = [
            confluence_stats[factor]['count'],
            confluence_stats[factor]['win_rate'] * 100,
            confluence_stats[factor]['ev']
        ]
        data.append(row)
    
    df_heatmap = pd.DataFrame(data, index=factors, columns=['Trades', 'Win Rate %', 'EV (R)'])
    
    # Normalize for heatmap colors
    df_normalized = df_heatmap.copy()
    for col in df_normalized.columns:
        df_normalized[col] = (df_normalized[col] - df_normalized[col].min()) / \
                            (df_normalized[col].max() - df_normalized[col].min() + 1e-10)
    
    # Plot heatmap
    sns.heatmap(df_normalized, annot=df_heatmap, fmt='.1f', cmap='RdYlGn',
               ax=ax, cbar_kws={'label': 'Normalized Score'})
    
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel('Metric')
    ax.set_ylabel('Confluence Factor')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📊 Chart saved to {save_path}")
    
    return fig


def plot_outcome_distribution(
    results: List[Dict],
    title: str = "Trade Outcome Distribution",
    figsize: tuple = (10, 6),
    save_path: Optional[str] = None
) -> plt.Figure:
    """
    Plot distribution of trade outcomes.
    
    Args:
        results: List of trade result dictionaries
        title: Chart title
        figsize: Figure size
        save_path: Path to save figure
    
    Returns:
        matplotlib Figure
    """
    fig, axes = plt.subplots(1, 2, figsize=figsize)
    
    # Count outcomes
    outcomes = [r['outcome'] for r in results]
    outcome_counts = pd.Series(outcomes).value_counts()
    
    # Pie chart
    ax1 = axes[0]
    colors = {'TP1_HIT': 'lightgreen', 'TP2_HIT': 'green', 'SL_HIT': 'red', 'OPEN': 'gray'}
    pie_colors = [colors.get(o, 'blue') for o in outcome_counts.index]
    
    ax1.pie(outcome_counts.values, labels=outcome_counts.index, autopct='%1.1f%%',
           colors=pie_colors, startangle=90)
    ax1.set_title('Outcome Distribution')
    
    # Bar chart by direction
    ax2 = axes[1]
    buy_results = [r for r in results if r['direction'] == 'BUY']
    sell_results = [r for r in results if r['direction'] == 'SELL']
    
    buy_wins = sum(1 for r in buy_results if r['outcome'] in ['TP1_HIT', 'TP2_HIT'])
    sell_wins = sum(1 for r in sell_results if r['outcome'] in ['TP1_HIT', 'TP2_HIT'])
    
    x = ['BUY', 'SELL']
    wins = [buy_wins, sell_wins]
    totals = [len(buy_results), len(sell_results)]
    
    ax2.bar(x, totals, color='lightgray', label='Total')
    ax2.bar(x, wins, color='green', alpha=0.7, label='Wins')
    ax2.set_ylabel('Count')
    ax2.set_title('Performance by Direction')
    ax2.legend()
    
    plt.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📊 Chart saved to {save_path}")
    
    return fig
