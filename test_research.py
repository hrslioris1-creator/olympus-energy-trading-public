import unittest
from datetime import date, timedelta
from research import forecast


def sample_days():
    return [dict(day=str(date(2026,1,1)+timedelta(days=i)),version=1,
                 rows=[['',90+i+j%12,1] for j in range(96)]) for i in range(36)]


class Research(unittest.TestCase):
    def test_asof(self):
        days = sample_days()
        records = forecast(days)
        self.assertTrue(records)
        last = days[-1]['pred']
        for d in days[-2:]:
            for r in d['rows']:
                r[1] += 999
        forecast(days)
        self.assertEqual(last, days[-1]['pred'])
        self.assertEqual(records[-1]['train_end'], date.fromisoformat(days[-1]['day'])-timedelta(days=2))

    def test_gap(self):
        days = sample_days()
        days.pop(-8)
        forecast(days)
        self.assertNotIn('pred',days[-1])

    def test_signed_trade(self):
        from research import trade
        d=dict(day='test', pred=[115,85,110],naive=[100]*3,rows=[['',120],['',80],['',0]])
        self.assertEqual([x['net'] for x in trade(d)], [4.75,4.75,0])
