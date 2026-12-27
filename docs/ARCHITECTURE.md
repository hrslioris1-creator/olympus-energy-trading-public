# Study design

CHRONOS validates a 723-day UTC grid and writes SQLite. Gaps above 2% in a series stop ingestion. The four price series come from Ember. POSEIDON displays five physical border flows and the reported aggregate. AEOLUS estimates solar plus onshore wind via LightGBM using the same feature set as price. Both fitted tasks use the hourly mean and sample standard deviation of each weather variable across six locations. One point per region is a proxy for geographic variation.

PROMETHEUS uses UTC calendar features, Greek price lags of 48, 72 and 168 hours, neighbouring prices, load, generation and aggregate flows lagged 72 hours and archived weather at a nominal 48-hour lead. Each 28-day block refits on older data excluding the previous 48 hours. Lagged observations update during each block. Feature gaps use training medians. Missing labels are excluded. This is a fixed-lead hourly replay, not an exact reconstruction of auction cutoffs or publication vintages.

One 28-day calibration fold precedes three evaluation folds. For each UTC day, use up to 56 earlier complete daily residual profiles with a 48-hour gap. Add hourly 10th and 90th residual quantiles to the blend. ORACLE flags predictions above training P95. The market context compares the daily forecast with a lagged four-week mean using ±20 €/MWh thresholds. ATHENA checks TreeSHAP additivity for LightGBM.

TITAN solves a mixed-integer schedule with one shared dispatch across residual scenarios. Minimise 75% expected loss plus 25% CVaR at 80%. State changes by 0.9 times charged MWh minus discharged MWh. Binary direction excludes simultaneous trades, even at negative prices. Power is capped at 25 MW and storage at 100 MWh. Empty boundaries, €2/MWh discharged. HERMES settles complete days at historical prices. No degradation beyond the fee, imbalance, order book, tax or capital costs.

AEGIS compares idle, single-cycle, TITAN and stress-scaled TITAN schedules. A €5,000 adverse-band budget scales each day's exposure linearly. Seven-day loss VaR and CVaR use 5,000 seeded independent resamples. No guarantee of tail protection. HELIOS embeds gzip JSON and runs locally without third-party scripts.

## Monitoring and decision rules

ORACLE compares each complete Greek UTC daily mean to the preceding 28 days, requiring 21 complete days and a minimum standard deviation of €1/MWh. Each one-sided CUSUM accumulates signed standardised deviations minus 0.5 with a floor of zero. Either score reaching 4 records an alert and resets both. Incomplete days reset accumulation. Signals are heuristic and carry a 48-hour embargo.

ZEUS evaluates TITAN's fixed schedule against each of four price paths at €2 per discharged MWh. With fewer than three positive votes or nonpositive average net it stays idle. Otherwise the adverse-band budget scales exposure, followed by one halving if three models agree or the last CUSUM alert is under seven days old at the cutoff. The renewable deviation is context only. The comparison uses full observed days and excludes real execution costs beyond the assumed fee.

HERMES price swaps are separate from the battery. Delivery covers [first hour, end hour) UTC. Net cash flow is signed energy times mean price minus signed energy times strike, less fees on absolute energy. A missing hour leaves the entire position unpriced. Net and gross exposure include unpriced entries. Positions are local to the browser and revalue on each snapshot. A 100 MW per-entry and 10,000 MWh aggregate cap are illustrative. No broker connection, user account, margining or real orders.

CHRONOS retries source downloads, validates latest-day coverage and records hashes. The scheduled build targets 09:37 UTC with three days of lag. Push checks run the same ingestion, analysis, tests and packaging without replacing the branch-based Pages deployment. Scheduled and manual runs additionally deploy after validation.

## JANUS browser checks

Run `python -m pip install playwright` then `python -m playwright install chromium` and `python scripts/check_janus.py` from the repository root. Set CHROMIUM to an existing Chrome executable to use that browser instead. The test generates a temporary workbook and CSV inputs on the local machine. It exercises time alignment, daylight saving transitions, gaps, negative prices, duplicate rejection, demo restoration, comparison and CSV export at two screen widths.
