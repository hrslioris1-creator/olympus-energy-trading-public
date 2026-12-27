"""Causal daily monitoring and simulation policy. No realized test-day prices."""

import numpy as np


def oracle(history):
    """Two-sided standardized Page CUSUM. Input ends at the embargo."""
    days = np.asarray(history, dtype=float).reshape(-1, 24)
    daily = np.where(np.isfinite(days).all(axis=1), days.mean(axis=1), np.nan)
    up = down = 0.0
    signal = 0
    age = -1
    for j in range(28, len(daily)):
        ref = daily[j - 28 : j]
        ref = ref[np.isfinite(ref)]
        if age >= 0:
            age += 1
        if not np.isfinite(daily[j]) or len(ref) < 21:
            up = down = 0.0
            continue
        z = (daily[j] - ref.mean()) / max(ref.std(ddof=1), 1)
        up = max(0.0, up + z - 0.5)
        down = max(0.0, down - z - 0.5)
        if max(up, down) >= 4:
            signal = 1 if up > down else -1
            age = 0
            up = down = 0.0
    return dict(cusumUp=up, cusumDown=down, shiftDirection=signal, shiftAge=age)


def zeus(day, regime, res_reference):
    """Compare four model-implied cash flows and cap stressed dispatch."""
    power = day.MW.to_numpy()
    cost = 2 * np.maximum(power, 0).sum()
    profits = power @ day[["Ridge", "Trees", "LightGBM", "XGBoost"]].to_numpy() - cost
    votes = int((profits > 0).sum())
    adverse = power @ np.where(power > 0, day.low, day.high) - cost
    scale = 1.0 if adverse >= -5000 else 5000 / -adverse
    if votes < 3 or profits.mean() <= 0:
        scale = 0.0
    if votes == 3 or 0 <= regime["shiftAge"] < 7:
        scale *= 0.5
    return dict(
        votes=votes,
        expected=profits.mean(),
        adverse=adverse,
        scale=scale,
        resDelta=day.RES.mean() - res_reference,
        modelDispersion=profits.std(),
    )
