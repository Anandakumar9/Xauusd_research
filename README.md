# MAATS Gold Research Engine

A quantitative research engine for XAUUSD (Gold) M15 historical data sourced from MetaTrader 5 (Exness Real).

## Overview

This system discovers statistical edge in reversal→continuation behaviors using:
- **ICT Concepts** (liquidity sweep, displacement, FVG)
- **Fibonacci Levels**
- **Gann Levels**
- **Support/Resistance**
- **ATR Regime Classification**
- **Session Context**

## Features

- ✅ **No Live Trading** - Research only
- ✅ **No Prediction/ML** - Pure statistical analysis
- ✅ **Deterministic Forward Testing**
- ✅ **Comprehensive Statistics**
- ✅ **Session-based Analysis**

## Project Structure

```
Multi-agent/
├── engine/
│   ├── data/           # MT5 connection and data fetching
│   ├── features/       # Technical indicators and feature extraction
│   ├── zone_agent/     # AI Zone Proposal agent
│   ├── stats/          # Forward testing and statistics
│   ├── viz/            # Visualization charts
│   ├── api/            # Export functions
│   ├── contracts.py    # Data contracts
│   └── pipeline.py     # Main orchestrator
├── notebooks/          # Jupyter notebooks
├── data/              # Output data and artifacts
├── run_research.py    # Quick start script
└── requirements.txt   # Dependencies
```

## Installation

1. Create a virtual environment:
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Ensure MetaTrader 5 is installed and running

## Usage

### Quick Start

```bash
python run_research.py
```

You will be prompted for your MT5 credentials.

### Programmatic Usage

```python
from engine.pipeline import MAATSPipeline

pipeline = MAATSPipeline(symbol="XAUUSDm")
results = pipeline.run(
    login=12345678,
    password="your_password",
    server="Exness-MT5Real"
)

# Access results
df = results['df']
statistics = results['statistics']
statistics.print_report()
```

## Task Graph

1. **fetch_data** - Connect to MT5 and fetch 3Y M15 data
2. **tag_sessions** - Classify candles by trading session
3. **extract_features** - Calculate technical indicators
4. **propose_zones** - Generate trading zone proposals
5. **forward_test** - Test zones against historical data
6. **compute_statistics** - Calculate performance metrics
7. **visualize** - Generate charts (optional)
8. **export** - Save artifacts to disk

## Zone Proposal (Agent-5)

**Input:** Last 200 M15 candles

**Output:** List of ZoneProposal for BUY and/or SELL

```python
class ZoneProposal(TypedDict):
    direction: Literal["BUY", "SELL"]
    entry: float
    stop: float
    tp1: float  # 1R
    tp2: float  # 2R
```

## Forward Test

For each proposal:
- R = abs(entry - stop)
- TP1 = entry ± 1*R
- TP2 = entry ± 2*R
- Track candle-by-candle until TP1/TP2/SL hit
- Log outcome, time-to-hit, max excursion

## Statistics

- TP1 hit rate
- TP2 hit rate
- SL rate
- Expectancy EV
- Session breakdown
- ATR regime breakdown
- Confluence breakdown

## Example Output

```
================================================================================
📊 FORWARD TEST STATISTICS REPORT
================================================================================

📈 OVERALL PERFORMANCE
   Total Trades: 1234
   TP1 Hits: 456 (45.6%)
   TP2 Hits: 234 (23.4%)
   SL Hits: 310 (31.0%)
   Win Rate: 69.0%

💰 EXPECTANCY
   Expected Value (EV): 0.45R
   Average R-Multiple: 0.52R

🌍 SESSION BREAKDOWN
   Asia: 312 trades, Win Rate: 65.2%, EV: 0.32R
   London: 423 trades, Win Rate: 71.4%, EV: 0.58R
   Overlap_LN_NY: 256 trades, Win Rate: 74.2%, EV: 0.67R
   NewYork: 243 trades, Win Rate: 64.8%, EV: 0.28R
================================================================================
```

## License

Research use only. Not for live trading.
