# OLYMPUS 2.0 • European power markets

[Open HELIOS →](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/) · [Greek guide](START-GR.md) · [Data & attribution](docs/DATA-POLICY.md) · [Methods](docs/ARCHITECTURE.md) · [Original synthetic lab](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/synthetic.html)

**Can an hourly Greek price model outperform last week's price, and how sensitive is a battery schedule to forecast errors?** Explore historical European day-ahead prices, Greek electricity flows, weather and generation. All forecasts are retrospective estimates. All trades are simulations.

### Release study · 2 October – 24 December 2026 UTC

The 723-day input window begins 1 January 2025. Four models train on growing windows. The final 84 days include 1,991 available Greek observations out of 2,016 hours. Restricting all models to hours with a weekly reference leaves 1,966 pairs.

| Method | MAE €/MWh | RMSE €/MWh |
|---|---:|---:|
| Same UTC hour last week | 70.26 | 94.11 |
| Ridge | 51.73 | 67.58 |
| Extra Trees | 50.73 | 67.64 |
| LightGBM | 49.82 | 65.09 |
| XGBoost | 50.15 | 66.20 |
| Equal-weight ensemble | **49.25** | **64.66** |

The 29.9% relative reduction in MAE describes this sample only. Revisions, weather coverage, a short holdout and regime shifts limit generalisation. Storage uses the 81 complete UTC days. [Research notes](docs/PORTFOLIO.md)

### Run locally

Open demo/index.html directly in a modern browser for the bundled replay. For a fresh build use Python 3.12 with OpenMP support.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python olympus.py --end 2026-12-24
```

The build downloads public inputs into results/, creates europe.sqlite and evaluation.csv, and rebuilds demo/index.html. Reuse matching local downloads with the same end date and --offline. Providers can revise history. Inspect source hashes in the dashboard. Use an end date at least three days behind UTC today. The Pages refresh job targets 09:37 UTC, subject to GitHub permissions and provider availability. The repository snapshot stays fixed between releases. The original 15-minute synthetic study remains available via python demo.py.

Independent educational research with AI assistance. No exchange affiliation, execution or investment advice.
