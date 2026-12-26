import unittest
from datetime import timedelta
from pathlib import Path
from demo import DAYS, START, SEED, IDA_DAYS


class PublicEdition(unittest.TestCase):
    def test_synthetic_periods(self):
        self.assertEqual(DAYS, 84)
        self.assertEqual(IDA_DAYS, 45)
        self.assertEqual((START + timedelta(days=DAYS - 1)).month, 9)

    def test_fixed_seed(self):
        self.assertEqual(SEED, 20261226)

    def test_no_real_market_manifest(self):
        self.assertFalse(Path('sources.sha256').exists())
        self.assertFalse(Path('reproduce.py').exists())

    def test_generated_demo_is_explicitly_synthetic(self):
        path = Path('demo/index.html')
        self.assertTrue(path.exists())
        html = path.read_text(encoding='utf8')
        self.assertIn('Synthetic Market Data · Research &amp; Simulation', html)
        self.assertIn('PUBLIC SYNTHETIC DEMO', html)
        self.assertNotIn('Source · <a href="https://www.enexgroup.gr', html)


if __name__ == '__main__':
    unittest.main()
