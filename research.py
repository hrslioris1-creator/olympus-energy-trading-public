"""Historical replay. Decision date D-1, with delivery history through D-2."""
from datetime import date, timedelta
import csv
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def write(out, name, rows):
    with (out / (name + '.csv')).open('w', newline='', encoding='utf8') as file:
        if rows:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)


def features(history, day):
    # Reject missing or transition days instead of inventing prices.
    prior = [history.get(day-timedelta(days=n)) for n in (2, 3, 7, 14)]
    if any(v is None or len(v) != 96 for v in prior):
        return None
    t = np.arange(96)*2*np.pi/96
    return np.column_stack([*prior, np.sin(t), np.cos(t), np.sin(2*t),
                            np.cos(2*t), np.full(96, day.weekday() >= 5)])


def forecast(days):
    history, training, records = {}, [], []
    for d in days:
        day = date.fromisoformat(d['day'])
        prices = np.array([r[1] for r in d['rows']])
        X = features(history, day)
        if X is not None and len(prices) == 96:
            train = [r for r in training if r[0] <= day-timedelta(days=2)]
            if len(train) >= 14 and d['version'] == 1:
                model = make_pipeline(StandardScaler(), Ridge(alpha=100))
                model.fit(np.vstack([r[1] for r in train]), np.concatenate([r[2] for r in train]))
                estimate = model.predict(X)
                forest = ExtraTreesRegressor(n_estimators=16, max_depth=8, min_samples_leaf=12,
                                             random_state=42, n_jobs=1)
                forest.fit(np.vstack([r[1] for r in train]), np.concatenate([r[2] for r in train]))
                d['trees'] = forest.predict(X).tolist()
                d['pred'] = estimate.tolist()
                d['naive'] = X[:, 2].tolist()
                for i, value in enumerate(estimate):
                    records.append(dict(day=d['day'], slot=i+1, train_end=train[-1][0],
                                        train_days=len(train), ridge=value,
                                        weekly=X[i, 2], trees=d['trees'][i], actual=prices[i]))
            if d['version'] == 1:
                training.append((day, X, prices))
        if d['version'] == 1:
            history[day] = prices
    return records


def enrich(days, out):
    write(out, 'forecasts', forecast(days))
    from backtest import replay
    write(out, 'spreads', replay(days))
    ledger = []
    for d in days:
        if 'pred' in d:
            orders = trade(d)
            ledger.extend(orders)
            d['book'] = [[o['signed_mwh'],o['net']] for o in orders]
    write(out, 'ledger', ledger)
    from battery import evaluate
    write(out, 'battery', evaluate(days))


def trade(day, mw=1., fee=1., threshold=10.):
    """Illustrative swap. Reference = prior-week MCP, not an available quote."""
    records = []
    for j, (pred, strike) in enumerate(zip(day['pred'], day['naive'])):
        direction = 1 if pred-strike > threshold else -1 if strike-pred > threshold else 0
        qty = direction*mw/4
        actual = day['rows'][j][1]
        pnl = qty*(actual-strike)-abs(qty)*fee
        records.append(dict(day=day['day'], slot=j+1, strike=strike, forecast=pred,
                            signed_mwh=qty, settlement=actual, fee=abs(qty)*fee, net=pnl))
    return records
