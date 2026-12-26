# OLYMPUS — Public Synthetic Edition v1.0

**Greek electricity market analytics | Python · SQLite · Machine Learning · Backtesting · Battery Optimization**

### [▶ Launch HELIOS Dashboard — Live Demo](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/)

Open the interactive synthetic-market dashboard directly in your browser. No installation required.

> **SYNTHETIC DATA ONLY.** The public demonstration uses original, algorithmically generated observations—not HEnEx publications, observed electricity prices, real cleared auctions, or trading records. This is a research prototype, not an exchange-integrated platform.

**Research question:** How can an electricity-market analysis pipeline validate quarter-hourly observations, compare forecasts, simulate two-auction spreads after costs, quantify risk, and schedule storage?

**[Live HELIOS Dashboard](https://hrslioris1-creator.github.io/olympus-energy-trading-public/demo/)** · **[Downloadable offline demo](demo/index.html)** · **[Portfolio summary](docs/PORTFOLIO.md)** · **[Architecture](docs/ARCHITECTURE.md)** · **[Οδηγός στα ελληνικά](START-GR.md)**

## What the public edition demonstrates

- **HELIOS:** offline interactive dashboard with daily prices, sell-side supply mix, descriptive analytics, trading and risk views.
- **PROMETHEUS:** walk-forward Ridge and Extra Trees price forecasting against a seven-day baseline.
- **HERMES:** illustrative *synthetic* price-swap ledger; it is not based on executable contracts.
- **AEGIS:** historical-sample VaR, drawdown and stress scenarios on the synthetic ledger.
- **TITAN:** mixed-integer battery charge/discharge scheduling with 100 MWh storage, 25 MW power and 90% round-trip efficiency.
- **Intraday / Backtest:** DAM/IDA1-style matched-slot *synthetic* auction spreads, with assumed round-trip costs and a hindsight scoring exercise.

![OLYMPUS architecture](docs/assets/architecture.svg)

## Quick start

Requires **Python 3.11+**. From the project root:

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python demo.py
```

Open **`demo/index.html`** in Chrome or Edge. It is an offline HTML application; no web server and **no HEnEx download** are needed. Running `demo.py` regenerates the same synthetic market values using a fixed random seed. Generated local data are written under `results/`, which is ignored by Git.

The repository also includes a prebuilt `demo/index.html`, so reviewers can try the interface without installing Python after downloading it.

## Illustrative research method

1. Generate 84 synthetic normal-length delivery days, each with 96 quarter-hourly market prices, volumes and technology shares, and 45 days of IDA1-style prices.
2. Write validated-shaped daily records to a local SQLite database. Run original forecasting, auction, synthetic swap and battery analytics.
3. For price forecasts, fit models using eligible earlier days only, with a history cutoff no later than D−2; compare forecasts with synthetic realized values.
4. For the two-auction simulation, derive a trading direction from the same-slot median synthetic IDA1−DAM spread on D−8 through D−2; score it on the synthetic current-day spread. Assume fills and vary round-trip cost.
5. Present results, dates, synthetic pricing profiles, risk statistics and storage schedules in the offline HELIOS dashboard.

Synthetic market data are not a calibrated or representative sample of actual HEnEx outcomes. Any backtest or P&L in the demonstration is a **software validation example**, not investment evidence or actual financial performance.

## Code map

| File | Function |
| --- | --- |
| `demo.py` | Deterministic synthetic DAM and IDA1-style dataset generator and HTML demo builder |
| `helios.py` | Market-record validation, SQLite schema, analytics exports and report assembly |
| `research.py` | Ridge/Extra Trees rolling forecast and synthetic ledger |
| `backtest.py` | Two-auction matched-slot strategy replay |
| `battery.py` | SciPy/HiGHS mixed-integer storage dispatch |
| `report.html` + `*.js` | Browser user interface and charts |
| `demo/index.html` | Standalone, ready-to-open synthetic dashboard |
| `test_*.py` | Offline tests including public-demo consistency |

## Testing and independent assessment

```bash
python -m unittest -v
python scripts/check_publication.py
```

Continuous integration runs the tests, rebuilds the synthetic demo and checks that no original market files or local databases were committed. See [architecture and limitations](docs/ARCHITECTURE.md).

The original, historical-data research edition is **separate and private**. It is not part of this repository, and no data, workbook hashes, embedded historical dashboards, or original HEnEx timeseries are distributed here.

## Source and attribution

Independent educational work **with AI assistance**. Market context and terminology reference the Hellenic Energy Exchange (HEnEx / EnExGroup); the included observations are **not sourced from HEnEx**. No affiliation, endorsement or connection to HEnEx, PPC or PPC Trading is claimed. See [Data policy](docs/DATA-POLICY.md).

**Status:** educational code portfolio; no brokerage connectivity, live orders, market eligibility, settlement integration, production controls or guarantee of real-world profitability.
