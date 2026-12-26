# OLYMPUS — Public Portfolio Case Study

**Power Market Analytics · Python · SQL · Machine Learning · Optimization**

## Problem
Build an auditable research workflow that turns 15-minute electricity-market-shaped records into analytics, forward-looking forecasts, simulated risk and battery schedules.

## Solution
The public edition generates a **deterministic synthetic market**, creates an SQLite dataset and exposes an interactive standalone browser dashboard. The source modules implement time-ordered Ridge/Extra Trees forecasting, a two-auction spread-replay exercise, a synthetic swap ledger, sample risk metrics, and mixed-integer storage optimization.

## Reviewer's route
1. Open [`demo/index.html`](../demo/index.html) (download locally) and try the Overview / Daily / Forecast / Intraday / Battery tabs.
2. Read [`research.py`](../research.py), [`backtest.py`](../backtest.py) and [`battery.py`](../battery.py).
3. Run `python -m unittest -v` and `python demo.py` to reproduce the synthetic demonstration.
4. Review the [architecture and assumptions](ARCHITECTURE.md).

## What this proves—and what it does not
It demonstrates working software, historical-style model design, time-indexed simulation, basic data checks, a complete UI and reproducible unit tests. **It does not prove a profitable strategy, observed HEnEx market performance, or actual trade execution.** All public prices, positions, auction spreads, P&L and forecasts are simulated from artificially generated data.

## Limitations
The generator is pedagogical, not calibrated; synthetic regimes cannot validate real exchange behavior. The spread backtest assumes friction and full fills but omits market access, liquidity, nominations, settlement, balancing, collateral and slippage. The battery omits capital and grid costs. Historical model-choice and look-ahead concerns would require independent datasets and a separate real-market evaluation.

Independent educational work with AI assistance, not affiliated with HEnEx or PPC.
