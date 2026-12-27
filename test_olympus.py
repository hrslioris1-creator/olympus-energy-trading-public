import base64, gzip, json, re, unittest
from pathlib import Path
import pandas as pd
import numpy as np
from olympus import storage, features


class MarketTests(unittest.TestCase):
    def test_snapshot(self):
        html = Path("demo/index.html").read_text()
        payload = re.search(r"H4sI[A-Za-z0-9+/=]{1000,}", html)[0]
        obj = json.loads(gzip.decompress(base64.b64decode(payload)))
        d = pd.DataFrame(obj["rows"], columns=obj["cols"])
        self.assertEqual(len(d), 84 * 24)
        self.assertGreater(d.Greece.count(), 0.95 * len(d))
        self.assertTrue((d.low <= d.high).all())
        self.assertTrue((d.MW.abs() <= 25.0001).all())
        self.assertTrue(d.MWh.between(-0.001, 100.001).all())
        np.testing.assert_allclose(d.MWh.iloc[23::24], 0, atol=0.001)
        np.testing.assert_allclose(
            d.filter(regex="^@").sum(axis=1) + d.base, d.LightGBM, atol=0.001
        )
        np.testing.assert_allclose(
            d[["Ridge", "Trees", "LightGBM", "XGBoost"]].mean(axis=1),
            d.Blend,
            atol=0.001,
        )

    def test_storage(self):
        p, s = storage(np.r_[np.full(12, -10), np.full(12, 60)], np.zeros((2, 24)))
        self.assertLess(p[:12].sum(), 0)
        np.testing.assert_allclose(
            np.cumsum(np.where(p < 0, -0.9 * p, -p)), s, atol=0.001
        )
        self.assertAlmostEqual(s[-1], 0)

    def test_lags(self):
        cols = [
            "Greece",
            "Bulgaria",
            "Italy",
            "Romania",
            "T",
            "W",
            "R",
            "Load",
            "Solar",
            "Wind onshore",
            "flow sum",
        ]
        d = pd.DataFrame(
            1.0, index=pd.date_range("2025-01-01", periods=240, freq="h"), columns=cols
        )
        before = features(d)
        d.iloc[-47:, [0, 1, 2, 3, 7, 8, 9, 10]] = 999
        pd.testing.assert_frame_equal(before, features(d))
