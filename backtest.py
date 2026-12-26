"""Two-auction replay using lagged spreads only."""
from datetime import date, timedelta
import numpy as np


def replay(days):
    history, records = {}, []
    for d in days:
        if 'ida' not in d or len(d['rows']) != 96:
            continue
        day = date.fromisoformat(d['day'])
        spread = np.asarray(d['ida']) - np.array([r[1] for r in d['rows']])
        if len(spread) != 96 or not np.isfinite(spread).all():
            raise ValueError('Invalid IDA1 series')
        lags = [history.get(day-timedelta(days=i)) for i in range(2,9)]
        if all(x is not None for x in lags):
            signal = np.median(lags, axis=0)
            order = np.where(np.abs(signal)>5, np.sign(signal)*.25, 0)
            d['signal'],d['qty'] = signal.tolist(),order.tolist()
            for j,q in enumerate(order):
                records.append(dict(day=d['day'],slot=j+1,history_end=day-timedelta(days=2),
                                    median=signal[j],signed_mwh=q,dam=d['rows'][j][1],
                                    ida1=d['ida'][j],gross=q*spread[j],net=q*spread[j]-abs(q)))
        history[day] = spread
    return records
