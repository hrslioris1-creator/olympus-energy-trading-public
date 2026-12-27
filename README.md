# OLYMPUS 2.0 • European power markets

[Open HELIOS →](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/) · [Greek guide](START-GR.md) · [Data & attribution](docs/DATA-POLICY.md) · [Methods](docs/ARCHITECTURE.md) · [Original synthetic lab](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/synthetic.html)

**Date navigation** · First day opens the start of the rolling 723-day market archive. Model start jumps to the final 84 days of out-of-sample evaluation. Latest returns to the last delivery day. Earlier CSV exports contain source fields only. Storage, model and risk statistics use only the evaluation period.

**Can an hourly Greek price model outperform last week's price, and how sensitive is a battery schedule to forecast errors?** Explore historical European day-ahead prices, Greek electricity flows, weather and generation. All forecasts are retrospective estimates. All trades are simulations.

## The eleven OLYMPUS modules

| Module | What you can explore |
|---|---|
| **HELIOS** | Navigate hourly market history, choose a UTC delivery day and export its data. |
| **CHRONOS** | Inspect source links, file hashes, delivery coverage and [daily refresh runs](https://github.com/hrslioris1-creator/olympus-energy-trading-public/actions/workflows/refresh.yml). |
| **AEOLUS** | Compare weather across Attica, Evia, Thessaly, Macedonia, Peloponnese and Thrace and evaluate Greek solar and onshore wind output. |
| **POSEIDON** | Compare four European price series and physical imports and exports on five Greek borders. |
| **PROMETHEUS** | Compare Ridge, Extra Trees, LightGBM, XGBoost and their blend against last week on common observations. |
| **ATHENA** | Trace the LightGBM price forecast to individual features using TreeSHAP. |
| **ORACLE** | Inspect extreme price alerts and two-sided CUSUM signals for persistent changes in daily prices. |
| **TITAN** | Schedule a 25 MW / 100 MWh battery across historical forecast-error scenarios. |
| **HERMES** | Build a browser-local paper portfolio of long and short price swaps, edit delivery hours and export the ledger. |
| **AEGIS** | Stress discharge costs and compare drawdown, simulated loss VaR and expected shortfall. |
| **ZEUS** | Combine four model votes, shift alerts and adverse cash flows to size simulated dispatch and compare outcomes with TITAN and idle. |

### Release study · 2 October – 24 December 2026 UTC

The 723-day input window begins 1 January 2025. Four models train on growing windows. The final 84 days include 1,991 available Greek observations out of 2,016 hours. Restricting all models to hours with a weekly reference leaves 1,966 pairs.

| Method | MAE €/MWh | RMSE €/MWh |
|---|---:|---:|
| Same UTC hour last week | 70.26 | 94.11 |
| Ridge | 52.53 | 67.92 |
| Extra Trees | 51.26 | 67.35 |
| LightGBM | **49.35** | **63.98** |
| XGBoost | 50.85 | 66.40 |
| Equal-weight ensemble | 49.68 | 64.55 |

LightGBM had the smallest error. Its 29.8% relative reduction in MAE versus the weekly reference describes this sample only. Revisions, weather coverage, a short holdout and regime shifts limit generalisation. Storage uses the 81 complete UTC days. [Research notes](docs/PORTFOLIO.md)

### Run locally

Open demo/index.html directly in a modern browser for the bundled replay. For a fresh build use Python 3.12 with OpenMP support.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python olympus.py --end 2026-12-24
```

The build downloads public inputs into results/, creates europe.sqlite and evaluation.csv, and rebuilds demo/index.html. Reuse matching local downloads with the same end date and --offline. Providers can revise history. Inspect source hashes in the dashboard. Use an end date at least three days behind UTC today. The Pages refresh job targets 09:37 UTC, subject to GitHub permissions and provider availability. The repository snapshot stays fixed between releases. The original 15-minute synthetic study remains available via python demo.py.

Independent educational research with AI assistance. No exchange affiliation, execution or investment advice.
