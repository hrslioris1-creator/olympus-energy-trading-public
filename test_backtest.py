import unittest
from backtest import replay
from test_research import sample_days
from research import forecast


class ReplayTests(unittest.TestCase):
    def days(self):
        ds = sample_days()[:9]
        for d in ds:
            d['ida'] = [r[1]+8 for r in d['rows']]
        return ds

    def test_warmup_and_cost(self):
        rows = replay(self.days())
        self.assertEqual(len(rows),96)
        self.assertEqual(rows[0]['net'],1.75)

    def test_spread_asof(self):
        ds=self.days()
        for d in ds[-2:]:
            d['ida']=[0]*96
        self.assertEqual(replay(ds)[0]['signed_mwh'],.25)

    def test_gap(self):
        ds=self.days()
        del ds[3]['ida']
        self.assertFalse(replay(ds))

    def test_tree_asof(self):
        ds=sample_days()
        forecast(ds)
        old=ds[-1]['trees']
        for d in ds[-2:]:
            for r in d['rows']:
                r[1]+=5000
        forecast(ds)
        self.assertEqual(old,ds[-1]['trees'])
