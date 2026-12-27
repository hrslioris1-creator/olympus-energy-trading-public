# Study design

CHRONOS validates a 723-day UTC grid and writes SQLite. Gaps above 2% in a series stop ingestion. The four price series come from Ember. POSEIDON displays five physical border flows and the reported aggregate. AEOLUS estimates solar plus onshore wind via LightGBM using the same feature set as price. Weather covers one Attica grid point and is not a national wind model.

PROMETHEUS uses UTC calendar features, Greek price lags of 48, 72 and 168 hours, neighbouring prices, load, generation and aggregate flows lagged 72 hours and archived weather at a nominal 48-hour lead. Each 28-day block refits on older data excluding the previous 48 hours. Lagged observations update during each block. Feature gaps use training medians. Missing labels are excluded. This is a fixed-lead hourly replay, not an exact reconstruction of auction cutoffs or publication vintages.

One 28-day calibration fold precedes three evaluation folds. For each UTC day, use up to 56 earlier complete daily residual profiles with a 48-hour gap. Add hourly 10th and 90th residual quantiles to the blend. ORACLE flags predictions above training P95. ZEUS compares the daily forecast with a lagged four-week mean using ±20 €/MWh thresholds. ATHENA checks TreeSHAP additivity for LightGBM.

TITAN solves a mixed-integer schedule with one shared dispatch across residual scenarios. Minimise 75% expected loss plus 25% CVaR at 80%. State changes by 0.9 times charged MWh minus discharged MWh. Binary direction excludes simultaneous trades, even at negative prices. Power is capped at 25 MW and storage at 100 MWh. Empty boundaries, €2/MWh discharged. HERMES settles complete days at historical prices. No degradation beyond the fee, imbalance, order book, tax or capital costs.

AEGIS compares idle, single-cycle, TITAN and stress-scaled TITAN schedules. A €5,000 adverse-band budget scales each day's exposure linearly. Seven-day loss VaR and CVaR use 5,000 seeded independent resamples. No guarantee of tail protection. HELIOS embeds gzip JSON and runs locally without third-party scripts.
