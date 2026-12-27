"""Reproducible, entirely synthetic Greek-style quarter-hour market demo.

All observations are generated from analytic functions and pseudorandom numbers;
none are copied from any exchange publication. Not a calibrated market model.
"""
from datetime import date, timedelta
from pathlib import Path
import hashlib
import json
import math
import shutil
import sqlite3
import numpy as np
import helios

SEED = 20261226
START = date(2025, 7, 1)
DAYS = 84
IDA_DAYS = 45


def create_demo():
    rng = np.random.default_rng(SEED)
    out = Path('results')
    out.mkdir(exist_ok=True)
    database = out / 'market.sqlite'
    if database.exists():
        database.unlink()
    db = sqlite3.connect(database)
    db.execute('CREATE TABLE sources(day TEXT PRIMARY KEY, version INTEGER, sha256 TEXT)')
    db.execute('CREATE TABLE intervals(day TEXT,slot INTEGER,clock TEXT,eur_mwh REAL,sell_mwh REAL,gap_mw REAL,PRIMARY KEY(day,slot))')
    db.execute('CREATE TABLE supply(day TEXT,slot INTEGER,category TEXT,mwh REAL CHECK(mwh>=0),PRIMARY KEY(day,slot,category))')
    db.execute('CREATE TABLE ida1(day TEXT,slot INTEGER,clock TEXT,price REAL,sha256 TEXT,PRIMARY KEY(day,slot))')
    for i in range(DAYS):
        delivery = START + timedelta(days=i)
        ds = delivery.isoformat()
        weekend = delivery.weekday() >= 5
        daily_wind = float(rng.normal(0, 0.17))
        daily_gas = float(rng.normal(0, 5))
        for q in range(96):
            hour = q / 4
            stamp = f'{q // 4:02d}:{(q % 4) * 15:02d}'
            solar = max(0, math.sin(math.pi * (hour - 6) / 13)) ** 1.8
            morning = math.exp(-((hour - 8) / 2.8) ** 2)
            evening = math.exp(-((hour - 19) / 2.8) ** 2)
            demand = 7200 + 1000 * morning + 1900 * evening - 600 * weekend + float(rng.normal(0, 80))
            total_mwh = demand / 4
            res_share = min(.76, max(.08, .23 + .35 * solar + daily_wind + .04 * math.sin(i / 5)))
            gas_share = max(.08, .37 - .20 * solar - .2 * daily_wind)
            import_share = max(.06, .23 - .10 * solar)
            hydro_share = .09
            remaining = 1 - res_share - gas_share - import_share - hydro_share
            if remaining < .02:
                denom = res_share + gas_share + import_share + hydro_share
                res_share *= .97 / denom
                gas_share *= .97 / denom
                import_share *= .97 / denom
                hydro_share *= .97 / denom
                remaining = .03
            vals = [res_share * .96, res_share * .04, gas_share, import_share, hydro_share, remaining]
            # Original scenario, not fitted to HEnEx records.
            price = 73 + 26 * evening + 16 * morning - 75 * solar - 37 * daily_wind + daily_gas + float(rng.normal(0, 6))
            if i % 23 == 8 and 11 <= hour <= 15:
                price -= 36
            price = round(price, 3)
            db.execute('INSERT INTO intervals VALUES(?,?,?,?,?,?)', (ds, q + 1, stamp, price, round(total_mwh, 6), 0.0))
            categories = ['RES', 'CRETE RENEWABLES', 'Natural Gas', 'Imports', 'Big Hydro', 'Lignite']
            for k, share in zip(categories, vals):
                db.execute('INSERT INTO supply VALUES(?,?,?,?)', (ds, q + 1, k, round(total_mwh * share, 8)))
            if i >= DAYS - IDA_DAYS:
                ida = round(price + 7 * math.sin(i / 3 + hour / 4) + float(rng.normal(0, 8)), 3)
                db.execute('INSERT INTO ida1 VALUES(?,?,?,?,?)', (ds, q + 1, stamp, ida, 'SYNTHETIC'))
        db.execute('INSERT INTO sources VALUES(?,?,?)', (ds, 1, hashlib.sha256(f'SYNTHETIC:{SEED}:{ds}'.encode()).hexdigest()))
    db.commit()
    helios.export(db)
    db.close()
    demo_dir = Path('demo')
    demo_dir.mkdir(exist_ok=True)
    shutil.copyfile(out / 'HELIOS.html', demo_dir / 'synthetic.html')
    print(f'Synthetic demonstration: {DAYS} days, {DAYS * 96} DAM slots, {IDA_DAYS} IDA1 days')
    print('Open demo/synthetic.html or results/HELIOS.html')


if __name__ == '__main__':
    create_demo()
