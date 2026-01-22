# MAATS_GOLD_RESEARCH_SPEC

## GOAL
Design a quant research engine for XAUUSD (Gold) M15 historical data sourced from MT5 (Exness Real).
System discovers statistical edge in reversal->continuation behaviors using ICT, Fib, Gann, FVG, S/R, ATR,
and session context. Includes AI Zone Proposal agent with forward testing.

## CONSTRAINTS
- No live trading
- No prediction/ML
- No optimization
- Research only
- Deterministic forward testing
- Data source: MT5 (Exness Real), 3Y, M15

## TASK GRAPH
1. fetch_data
2. tag_sessions
3. extract_features
4. propose_zones
5. forward_test
6. compute_statistics
7. visualize (optional)
8. export / save artifacts

## DATA CONTRACTS
### Candle
```
class Candle(TypedDict):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
```

### ZoneProposal
```
class ZoneProposal(TypedDict):
    direction: Literal["BUY","SELL"]
    entry: float
    stop: float
    tp1: float  # 1R
    tp2: float  # 2R
```

## ZONE PROPOSAL (AGENT-5)
Input: last 200 M15 candles
Output: list[ZoneProposal] for BUY and/or SELL

Uses:
- Fib levels
- Gann
- ICT (liquidity sweep, displacement, FVG)
- Support/Resistance
- ATR regime
- Session context

Recomputed every 15m.

## FORWARD TEST
For each proposal:
- R = abs(entry-stop)
- TP1 = entry + 1*R (buy) or entry - 1*R (sell)
- TP2 = entry + 2*R (buy) or entry - 2*R (sell)
- Track candle-by-candle until TP1/TP2/SL hit
- Log outcome, time-to-hit, max excursion

If new zone appears while open:
- adjust SL/TP (continue state model, interpretation B)

## STATISTICS
- TP1 hit rate
- TP2 hit rate
- SL rate
- Expectancy EV
- Session breakdown
- ATR regime breakdown
- Confluence breakdown

## EXAMPLE
BUY zone:
entry=2000, stop=1990 => R=10
TP1=2010, TP2=2020
Forward test result: TP1 hit, TP2 hit

SELL zone:
entry=1980, stop=1992 => R=12
TP1=1968, TP2=1956
Forward test result: SL hit

## REPO STRUCTURE
engine/
  data/
  features/
  zone_agent/
  stats/
  viz/
  api/
notebooks/
data/
