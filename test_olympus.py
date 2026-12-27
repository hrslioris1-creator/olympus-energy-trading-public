import base64, gzip, json, re, unittest
from pathlib import Path
import pandas as pd
import numpy as np
from olympus import storage, features
from chronos import REGIONS, WEATHER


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
        for region in REGIONS:
            for key in WEATHER:
                d[region + " " + key] = 1.0
        before = features(d)
        d.iloc[-47:, [0, 1, 2, 3, 7, 8, 9, 10]] = 999
        pd.testing.assert_frame_equal(before, features(d))

    def test_change_detector(self):
        from decisions import oracle

        for direction in [-1, 1]:
            prices = np.r_[np.ones(24 * 30) * 50, np.ones(24) * (50 + direction * 15)]
            outcome = oracle(prices)
            self.assertEqual(outcome["shiftDirection"], direction)
            self.assertEqual(outcome["shiftAge"], 0)
        self.assertEqual(oracle(np.ones(100 * 24))["shiftDirection"], 0)

    def test_policy(self):
        from decisions import zeus

        d = pd.DataFrame(
            dict(MW=[-10, 9], low=[0, -1000], high=[1000, 2000], RES=[10, 20])
        )
        for model in ["Ridge", "Trees", "LightGBM", "XGBoost"]:
            d[model] = [10, 100]
        initial = zeus(d, dict(shiftAge=-1), 10)
        self.assertAlmostEqual(initial["adverse"] * initial["scale"], -5000)
        self.assertAlmostEqual(
            zeus(d, dict(shiftAge=2), 10)["scale"], initial["scale"] / 2
        )
        d["Trees"] = d["Ridge"] = [200, 0]
        self.assertEqual(zeus(d, dict(shiftAge=-1), 10)["scale"], 0)

    def test_replay_integrity(self):
        html = Path("demo/index.html").read_text()
        payload = re.search(r"H4sI[A-Za-z0-9+/=]{1000,}", html)[0]
        self.assertEqual(
            html, Path("terminal.html").read_text().replace("PACKED_DATA", payload)
        )
        obj = json.loads(gzip.decompress(base64.b64decode(payload)))
        self.assertEqual(set(obj["regions"]), set(REGIONS))
        d = pd.DataFrame(obj["rows"], columns=obj["cols"])
        self.assertTrue(d.scale.between(0, 1).all())
        self.assertTrue(d.votes.between(0, 4).all())
        self.assertGreaterEqual((d.scale * d.adverse).min(), -5002)
        for k in REGIONS:
            self.assertIn(k, obj["sources"])
            for field in WEATHER:
                self.assertGreater(d[k + " " + field].count(), 0.9 * len(d))

    def test_market_archive(self):
        html = Path("demo/index.html").read_text()
        payload = re.search(r"H4sI[A-Za-z0-9+/=]{1000,}", html)[0]
        obj = json.loads(gzip.decompress(base64.b64decode(payload)))
        self.assertEqual(len(obj["archive"]) + len(obj["rows"]), 723 * 24)
        self.assertEqual(
            pd.Timestamp(obj["archiveStart"]) + pd.Timedelta(hours=len(obj["archive"])),
            pd.Timestamp(obj["start"]),
        )
        self.assertNotIn("Blend", obj["archiveCols"])
        self.assertIn("Greece", obj["archiveCols"])
        self.assertTrue(
            all(len(row) == len(obj["archiveCols"]) for row in obj["archive"])
        )
