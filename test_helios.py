import sqlite3
import unittest
from datetime import date
from helios import aggregate, save, slots

DAY = date(2026, 12, 26)


def sample():
    return [dict(TARGET='DAM', BIDDING_ZONE_DESCR='Mainland Greece',
                 DDAY='20261226', VER=1, DELIVERY_DURATION=15, SIDE_DESCR=side,
                 ASSET_DESCR='test', CLASSIFICATION='RES', SORT=i+1,
                 DELIVERY_MTU=f'2026-12-26 {i//4:02}:{15*(i%4):02}:00',
                 MCP=-10, TOTAL_TRADES=40)
            for i in range(96) for side in ('Buy', 'Sell')]


class TestMarket(unittest.TestCase):
    def test_energy_negative_price(self):
        self.assertEqual(aggregate(sample(), DAY, 1)[0][3:6], (-10, 10, 0))

    def test_missing(self):
        with self.assertRaises(ValueError):
            aggregate(sample()[2:], DAY, 1)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            aggregate(sample()+sample()[:1], DAY, 1)

    def test_conflict(self):
        rows = sample()
        rows[0]['MCP'] = 1
        with self.assertRaises(ValueError):
            aggregate(rows, DAY, 1)

    def test_balance(self):
        rows = sample()
        rows[0]['TOTAL_TRADES'] = 42
        with self.assertRaises(ValueError):
            aggregate(rows, DAY, 1)

    def test_dst_counts(self):
        self.assertEqual([slots(date(2026, m, d)) for m,d in [(3,29),(10,25)]], [92,100])

    def test_repeat(self):
        db = sqlite3.connect(':memory:')
        for _ in range(2):
            save(db, DAY, 1, b'test', aggregate(sample(), DAY, 1))
        self.assertEqual(db.execute('SELECT count(*) FROM intervals').fetchone()[0], 96)
        db.close()

    def test_sell_only(self):
        rows = sample()
        rows[0]['CLASSIFICATION'] = 'LOAD'
        self.assertEqual(aggregate(rows, DAY, 1)[0][6], {'RES':10})

    def test_split_categories(self):
        rows = sample()
        rows[1]['TOTAL_TRADES'] = 32
        rows.append(dict(rows[1], CLASSIFICATION='Imports', TOTAL_TRADES=8))
        self.assertEqual(aggregate(rows, DAY, 1)[0][6], {'RES':8, 'Imports':2})

    def test_unknown_category(self):
        rows = sample()
        rows[1]['CLASSIFICATION'] = 'unknown'
        with self.assertRaises(ValueError):
            aggregate(rows, DAY, 1)

    def test_mix_revision(self):
        db = sqlite3.connect(':memory:')
        rows = sample()
        save(db, DAY, 1, b'first', aggregate(rows, DAY, 1))
        for row in rows:
            row.update(VER=2, CLASSIFICATION='Storage')
        save(db, DAY, 2, b'second', aggregate(rows, DAY, 2))
        self.assertEqual(db.execute('SELECT DISTINCT category FROM supply').fetchall(), [('Storage',)])
        db.close()
