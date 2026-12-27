"""Expanding-window Greek hourly market research."""

import argparse, json, base64, gzip
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import ExtraTreesRegressor
from lightgbm import LGBMRegressor
from xgboost import XGBRegressor
from chronos import build, ROOT, REGIONS, WEATHER
from decisions import oracle, zeus


def features(d):
    i = d.index
    x = pd.DataFrame(dict(hour=i.hour, weekday=i.dayofweek, month=i.month), index=i)
    for lag in (48, 72, 168):
        x[f"Greek price {lag}h ago"] = d.Greece.shift(lag)
    for k in [
        "Bulgaria",
        "Italy",
        "Romania",
        "Load",
        "Solar",
        "Wind onshore",
        "flow sum",
    ]:
        x[k + " 72h ago"] = d[k].shift(72)
    for key, label in zip(WEATHER, ["Temperature", "Wind speed", "Radiation"]):
        regional = d[[region + " " + key for region in REGIONS]]
        x[label + " mean"] = regional.mean(axis=1)
        x[label + " spread"] = regional.std(axis=1)
    return x


def storage(p, errors):
    # 24 charge, discharge, direction flags, VaR threshold and tail excesses
    prices = p + errors
    n = len(prices)
    loss = np.c_[prices, 2 - prices]
    soc = np.tril(np.ones((24, 24))) @ np.c_[0.9 * np.eye(24), -np.eye(24)]
    size = 73 + n
    A = np.eye(size)
    con = [
        LinearConstraint(soc @ A[:48], 0, [100] * 23 + [0]),
        LinearConstraint(A[:24] - 25 * A[48:72], -np.inf, 0),
        LinearConstraint(A[24:48] + 25 * A[48:72], -np.inf, 25),
        LinearConstraint(loss @ A[:48] - A[72] - A[73:], -np.inf, 0),
    ]
    opt = milp(
        np.r_[0.75 * loss.mean(0), np.zeros(24), 0.25, np.full(n, 0.25 / (0.2 * n))],
        integrality=np.r_[np.zeros(48), np.ones(24), np.zeros(1 + n)],
        bounds=Bounds(
            np.r_[np.zeros(72), -np.inf, np.zeros(n)],
            np.r_[np.full(48, 25), np.ones(24), np.full(n + 1, np.inf)],
        ),
        constraints=con,
    )
    if not opt.success:
        raise RuntimeError(opt.message)
    return opt.x[24:48] - opt.x[:24], soc @ opt.x[:48]


def evaluate(d):
    x = features(d)
    y = d.Greece
    res = d.Solar + d["Wind onshore"]
    runs = []
    for offset in range(112, 0, -28):
        start = len(d) - 24 * offset
        train = x.iloc[168 : start - 48]
        test = x.iloc[start : start + 672]
        med = train.median()
        train = train.fillna(med)
        z = test.fillna(med)
        r = d.loc[test.index].copy()
        r["Weekly"] = y.shift(168).loc[test.index]
        models = {
            "Ridge": make_pipeline(StandardScaler(), Ridge(10)),
            "Trees": ExtraTreesRegressor(
                n_estimators=60, min_samples_leaf=4, n_jobs=2, random_state=42
            ),
            "LightGBM": LGBMRegressor(verbosity=-1, random_state=42, n_jobs=2),
            "XGBoost": XGBRegressor(
                n_estimators=110,
                max_depth=5,
                learning_rate=0.07,
                random_state=42,
                n_jobs=2,
            ),
        }
        for name, m in models.items():
            t = y[train.index].dropna()
            m.fit(train.loc[t.index], t)
            r[name] = m.predict(z)
        r["Blend"] = r[list(models)].mean(axis=1)
        shap = models["LightGBM"].booster_.predict(z, pred_contrib=True)
        if not np.allclose(shap.sum(1), r.LightGBM):
            raise ValueError("SHAP")
        r["base"] = shap[:, -1]
        for j, k in enumerate(x):
            r["@" + k] = shap[:, j]
        t = res[train.index].dropna()
        r["RES"] = (
            LGBMRegressor(verbosity=-1, n_jobs=2, random_state=42)
            .fit(train.loc[t.index], t)
            .predict(z)
            .clip(0)
        )
        r["spike"] = y.iloc[: start - 48].quantile(0.95)
        r["center"] = y.iloc[start - 48 - 28 * 24 : start - 48].mean()
        r["fold"] = 5 - offset // 28
        runs.append(r)
    panel = pd.concat(runs)
    errors = panel.Greece - panel.Blend
    for start in range(672, len(panel), 24):
        hist = errors.iloc[: start - 48].to_numpy().reshape(-1, 24)
        hist = hist[np.isfinite(hist).all(1)][-56:]
        if len(hist) < 15:
            raise ValueError("Too few residual days")
        ix = panel.index[start : start + 24]
        p = panel.loc[ix, "Blend"].values
        panel.loc[ix, "low"], panel.loc[ix, "high"] = p + np.quantile(
            hist, [0.1, 0.9], axis=0
        )
        panel.loc[ix, "MW"], panel.loc[ix, "MWh"] = storage(p, hist)
        cutoff = len(d) - len(panel) + start - 48
        regime = oracle(y.iloc[:cutoff])
        policy = zeus(panel.loc[ix], regime, res.iloc[cutoff - 672 : cutoff].mean())
        for key, value in {**regime, **policy}.items():
            panel.loc[ix, key] = value
    return panel.iloc[672:].copy()


def publish(r, manifest, d):
    history = d.loc[d.index < r.index[0]]
    if not d.index.equals(
        pd.date_range(d.index[0], periods=723 * 24, freq="h")
    ) or not r.index.equals(d.index[-84 * 24 :]):
        raise ValueError("Noncontiguous history or overlapping evaluation")
    if r.Greece.isna().mean() > 0.05:
        raise ValueError("Incomplete evaluation")
    r.to_csv(ROOT / "evaluation.csv")
    data = dict(
        start=r.index[0].isoformat() + "Z",
        archiveStart=history.index[0].isoformat() + "Z",
        archiveCols=list(history),
        archive=json.loads(history.to_json(orient="values", double_precision=5)),
        sources=manifest,
        regions=REGIONS,
        cols=list(r),
        rows=json.loads(r.to_json(orient="values", double_precision=5)),
    )
    payload = base64.b64encode(
        gzip.compress(
            json.dumps(data, separators=(",", ":"), allow_nan=False).encode(), mtime=0
        )
    ).decode()
    html = Path("terminal.html").read_text().replace("PACKED_DATA", payload)
    Path("demo/index.html").write_text(html)
    a = r.dropna(subset=["Greece", "Weekly"])
    print(len(a), a.index.min(), a.index.max())
    for k in ["Weekly", "Ridge", "Trees", "LightGBM", "XGBoost", "Blend"]:
        e = a[k] - a.Greece
        print(k, e.abs().mean(), np.sqrt((e**2).mean()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 12, 24))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    d, manifest = build(args.end, args.offline)
    r = evaluate(d)
    (ROOT / "sources.json").write_text(json.dumps(manifest))
    publish(r, manifest, d)
