"""Public European hourly research panel. All timestamps UTC."""

from pathlib import Path
from datetime import timedelta
import time
import hashlib, json, sqlite3, zipfile, urllib.request
import numpy as np
import pandas as pd

ROOT = Path("results")
REGIONS = {
    "Attica": (38, 23.7),
    "Evia": (38.59, 24.1),
    "Thessaly": (39.64, 22.42),
    "Macedonia": (40.64, 22.94),
    "Peloponnese": (37.51, 22.37),
    "Thrace": (41.12, 25.41),
}
WEATHER = ["temperature_2m", "wind_speed_100m", "shortwave_radiation"]


def sources(end):
    start = end - timedelta(days=722)
    query = f"?country=gr&start={start-timedelta(days=1)}&end={end+timedelta(days=1)}"
    return dict(
        ember="https://files.ember-energy.org/public-downloads/price/outputs/european_wholesale_electricity_price_data_hourly.zip",
        **{
            region: f"https://previous-runs-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&start_date={start}&end_date={end}&hourly=temperature_2m_previous_day2,wind_speed_100m_previous_day2,shortwave_radiation_previous_day2"
            for region, (lat, lon) in REGIONS.items()
        },
        **{
            k: "https://api.energy-charts.info/" + k + query
            for k in ("public_power", "cbpf")
        },
    )


def build(end, offline=False):
    ROOT.mkdir(exist_ok=True)
    urls = sources(end)
    manifest = {}
    for k, url in urls.items():
        p = ROOT / k
        if not offline:
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(url, timeout=180) as response:
                        payload = response.read()
                    if k == "ember":
                        import io

                        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                            if "Greece.csv" not in archive.namelist():
                                raise ValueError(k)
                    else:
                        json.loads(payload)
                    p.write_bytes(payload)
                    print("Fetched", k, flush=True)
                    break
                except (OSError, ValueError, zipfile.BadZipFile):
                    if attempt == 2:
                        raise
                    time.sleep(10 * (attempt + 1))
        manifest[k] = [url, hashlib.sha256(p.read_bytes()).hexdigest()]
    idx = pd.date_range(end - timedelta(days=722), periods=723 * 24, freq="h")
    df = pd.DataFrame(index=idx)
    with zipfile.ZipFile(ROOT / "ember") as z:
        for country in ["Greece", "Bulgaria", "Italy", "Romania"]:
            a = pd.read_csv(
                z.open(country + ".csv"), parse_dates=["Datetime (UTC)"]
            ).set_index("Datetime (UTC)")
            df[country] = a["Price (EUR/MWhe)"]
    for region in REGIONS:
        w = pd.DataFrame(json.loads((ROOT / region).read_bytes())["hourly"])
        w.index = pd.to_datetime(w.pop("time"))
        for key in WEATHER:
            df[region + " " + key] = w[key + "_previous_day2"]
    for k, fields in [
        ("cbpf", ["Albania", "Bulgaria", "Italy", "North Macedonia", "Turkey", "sum"]),
        ("public_power", ["Solar", "Wind onshore", "Load"]),
    ]:
        a = json.loads((ROOT / k).read_bytes())
        items = {
            i["name"]: i["data"]
            for i in a["countries" if k == "cbpf" else "production_types"]
        }
        for field in fields:
            series = pd.Series(
                items[field], index=pd.to_datetime(a["unix_seconds"], unit="s")
            )
            df[("flow " if k == "cbpf" else "") + field] = (
                series.resample("h").mean().where(series.resample("h").count() == 1)
            )
    if df.isna().mean().max() > 0.02 or np.isinf(df.values).any():
        raise ValueError(str(df.isna().sum()))
    if (
        df.tail(24)[
            [
                "Greece",
                "Load",
                "flow sum",
                *[region + " temperature_2m" for region in REGIONS],
            ]
        ]
        .count()
        .min()
        < 20
    ):
        raise ValueError("Latest UTC delivery day is incomplete")
    with sqlite3.connect(ROOT / "europe.sqlite") as db:
        df.to_sql("hourly", db, if_exists="replace", index_label="utc")
        db.execute("create unique index stamp on hourly(utc)")
    return df, manifest
