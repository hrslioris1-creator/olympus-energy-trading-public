"""HELIOS | Greek Day-Ahead Market • quarter-hourly reports."""
import argparse
import csv
import hashlib
import json
import math
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import urlopen, Request
from io import BytesIO

from openpyxl import load_workbook
from release import VERSION
from research import enrich

BASE = 'https://www.enexgroup.gr/documents/20126/200106/'
OUT = Path('results')
CATEGORIES = ('RES', 'CRETE RENEWABLES', 'Natural Gas', 'Imports',
              'Big Hydro', 'Lignite', 'Storage', 'CRETE CONVENTIONAL', 'HV')


def filename(day, version):
    return f'{day:%Y%m%d}_EL-DAM_Results_EN_v{version:02d}.xlsx'


def slots(day):
    # Last Sundays in March / October under current European DST rules.
    if day.month in (3, 10) and day.weekday() == 6 and day.day >= 25:
        return 92 if day.month == 3 else 100
    return 96


def aggregate(rows, day, version, market='DAM'):
    seen, periods = set(), {}
    for row in rows:
        if 'PUB_TIME' in row and datetime.fromisoformat(str(row['PUB_TIME'])).date() >= day:
            raise ValueError('Publication on or after delivery date')
        if row['TARGET'] != market or row['BIDDING_ZONE_DESCR'] != 'Mainland Greece':
            raise ValueError('Unexpected market or zone')
        if (str(row['DDAY']) != day.strftime('%Y%m%d') or row['VER'] != version
                or row['DELIVERY_DURATION'] != 15):
            raise ValueError('Check delivery date, revision and 15-minute resolution')
        side = row['SIDE_DESCR']
        i = int(row['SORT'])
        stamp = datetime.fromisoformat(str(row['DELIVERY_MTU']))
        if (stamp.date() != day or stamp.minute % 15 or stamp.second or i != row['SORT']
                or side not in ('Buy', 'Sell')):
            raise ValueError('Invalid delivery interval or side')
        if slots(day) == 96 and stamp.hour * 4 + stamp.minute // 15 != i - 1:
            raise ValueError('Clock and SORT disagree')
        key = (i, side, row['ASSET_DESCR'], row['CLASSIFICATION'])
        if key in seen:
            raise ValueError(f'Duplicate {key}')
        seen.add(key)
        price, mw = float(row['MCP']), float(row['TOTAL_TRADES'])
        if not math.isfinite(price) or not math.isfinite(mw) or mw < 0:
            raise ValueError('Invalid price or volume')
        p = periods.setdefault(i, [stamp, price, 0., 0., {}])
        if p[:2] != [stamp, price]:
            raise ValueError(f'Inconsistent clock or MCP at {i}')
        p[2 if side == 'Sell' else 3] += mw
        if side == 'Sell' and market == 'DAM':
            category = row['CLASSIFICATION']
            if category not in CATEGORIES:
                raise ValueError(f'Unmapped sell class {category!r}')
            p[4][category] = p[4].get(category, 0.) + mw / 4
    if set(periods) != set(range(1, slots(day) + 1)):
        raise ValueError('Incomplete day')
    result = []
    for i, (stamp, price, sell, buy, mix) in sorted(periods.items()):
        if min(buy, sell) <= 0 or abs(buy - sell) > 0.5:
            raise ValueError(f'Check buy/sell balance at {i}')
        result.append((day.isoformat(), i, stamp.strftime('%H:%M'), price,
                       round(sell / 4, 6), round(buy - sell, 6), mix))
    return result


def read_day(data, day, version, market='DAM'):
    book = load_workbook(BytesIO(data), data_only=True, read_only=True)
    try:
        sheet = book[f'EL-{market}_Results']
        sheet.reset_dimensions()  # Some workbooks advertise only A1.
        rows = iter(sheet.values)
        header = next(rows)
        if 'PUB_TIME' not in header:
            raise ValueError('Publication timestamp required')
        return aggregate((dict(zip(header, r)) for r in rows if any(r)), day, version, market)
    finally:
        book.close()


def save(db, day, version, data, rows):
    db.execute('CREATE TABLE IF NOT EXISTS sources(day TEXT PRIMARY KEY, version INTEGER, sha256 TEXT)')
    db.execute('''CREATE TABLE IF NOT EXISTS intervals(
        day TEXT, slot INTEGER, clock TEXT, eur_mwh REAL, sell_mwh REAL, gap_mw REAL,
        PRIMARY KEY(day,slot))''')
    old = db.execute('SELECT version FROM sources WHERE day=?', (day.isoformat(),)).fetchone()
    if old and old[0] > version:
        raise ValueError('Refusing to overwrite newer version')
    db.execute('INSERT OR REPLACE INTO sources VALUES(?,?,?)',
               (day.isoformat(), version, hashlib.sha256(data).hexdigest()))
    db.execute('DELETE FROM intervals WHERE day=?', (day.isoformat(),))
    db.executemany('INSERT INTO intervals VALUES(?,?,?,?,?,?)', (r[:6] for r in rows))
    db.execute("""CREATE TABLE IF NOT EXISTS supply(
        day TEXT, slot INTEGER, category TEXT, mwh REAL CHECK(mwh>=0),
        PRIMARY KEY(day,slot,category))""")
    db.execute('DELETE FROM supply WHERE day=?', (day.isoformat(),))
    db.executemany('INSERT INTO supply VALUES(?,?,?,?)',
                   ((r[0],r[1],k,round(v,8)) for r in rows for k,v in r[6].items()))


def export(db):
    daily = []
    for table, order in [('sources', 'day'), ('intervals', 'day,slot'), ('supply','day,slot,category')]:
        query = db.execute(f'SELECT * FROM {table} ORDER BY {order}')
        with (OUT / (table + '.csv')).open('w', newline='', encoding='utf8') as file:
            writer = csv.writer(file)
            writer.writerow([c[0] for c in query.description])
            writer.writerows(query)
    for day, version in db.execute('SELECT day,version FROM sources ORDER BY day'):
        rows = db.execute('SELECT clock,eur_mwh,sell_mwh FROM intervals WHERE day=? ORDER BY slot',
                          (day,)).fetchall()
        mix = [[0.] * len(CATEGORIES) for _ in rows]
        for slot, category, mwh in db.execute('SELECT slot,category,mwh FROM supply WHERE day=?', (day,)):
            mix[slot-1][CATEGORIES.index(category)] = mwh
        for row, amounts in zip(rows, mix):
            if abs(sum(amounts)-row[2]) > 0.00001:
                raise ValueError(f'Unbalanced supply on {day}')
        daily.append(dict(day=day, version=version, rows=rows, mix=mix))
    # Analytics consume only the validated, ordered market records.
    db.execute('CREATE TABLE IF NOT EXISTS ida1(day TEXT,slot INTEGER,clock TEXT,price REAL,sha256 TEXT,PRIMARY KEY(day,slot))')
    for d in daily:
        paired = db.execute('SELECT slot,clock,price FROM ida1 WHERE day=? ORDER BY slot',(d['day'],)).fetchall()
        if paired and d['version']==1:
            if [(r[0],r[1]) for r in paired]!=list(enumerate([r[0] for r in d['rows']],1)):
                raise ValueError('IDA1 and DAM clocks differ')
            d['ida'] = [r[2] for r in paired]
    enrich(daily, OUT)
    root = Path(__file__).parent
    scripts = '\n'.join(f.read_text(encoding='utf8') for f in sorted(root.glob('*.js')))
    template = Path(__file__).with_name('report.html').read_text(encoding='utf8')
    (OUT / 'HELIOS.html').write_text(template.replace('__APP__',scripts).replace('__VERSION__',VERSION).replace('__DATA__', json.dumps(daily)).replace('__CATEGORIES__',json.dumps(CATEGORIES)), encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('start', type=date.fromisoformat)
    parser.add_argument('end', type=date.fromisoformat, nargs='?')
    parser.add_argument('--local', type=Path, help='Directory of original workbooks')
    parser.add_argument('--version', type=int, default=1)
    parser.add_argument('--ida-from', type=date.fromisoformat, help='Also import IDA1 v01 from this day')
    args = parser.parse_args()
    if args.ida_from and (args.version!=1 or not args.start<=args.ida_from<=(args.end or args.start)):
        parser.error('IDA1 requires v01 and a date within the import range')
    day, end = args.start, args.end or args.start
    if end < day or not 1 <= args.version <= 99:
        parser.error('Invalid dates or version')
    OUT.mkdir(exist_ok=True)
    db = sqlite3.connect(OUT / 'market.sqlite')
    with db:
        while day <= end:
            name = filename(day, args.version)
            print(name, flush=True)
            if args.local:
                data = (args.local / name).read_bytes()
            else:
                with urlopen(Request(BASE + name, headers={"User-Agent": f"OLYMPUS-HELIOS/{VERSION} (educational market analysis)"}), timeout=40) as response:
                    data = response.read()
            rows = read_day(data, day, args.version)
            save(db, day, args.version, data, rows)
            if args.ida_from and day >= args.ida_from:
                ida_name=name.replace('DAM','IDA1')
                if args.local:
                    payload=(args.local / ida_name).read_bytes()
                else:
                    url=BASE.replace('200106','3257249')+ida_name
                    with urlopen(Request(url,headers={'User-Agent':f'OLYMPUS/{VERSION} (educational market analysis)'}),timeout=40) as response:
                        payload=response.read()
                prices=read_day(payload,day,1,'IDA1')
                db.execute('CREATE TABLE IF NOT EXISTS ida1(day TEXT,slot INTEGER,clock TEXT,price REAL,sha256 TEXT,PRIMARY KEY(day,slot))')
                digest=hashlib.sha256(payload).hexdigest()
                db.execute('DELETE FROM ida1 WHERE day=?',(day.isoformat(),))
                db.executemany('INSERT INTO ida1 VALUES(?,?,?,?,?)',[(*r[:4],digest) for r in prices])
            day += timedelta(days=1)
    export(db)
    db.close()
    print('Open results/HELIOS.html')


if __name__ == '__main__':
    main()
