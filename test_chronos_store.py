import os
import unittest
from chronos_store import init, save, fetch, validate


def sample(value):
    return dict(
        created="2025-01-02T00:00:00Z",
        sources=[dict(name="example", config={})],
        errors=[],
        points=[
            dict(market="Greece", cur="EUR", step=15, t=0, value=value, source=0, row=2)
        ],
    )


class Store(unittest.TestCase):
    def test_duplicates(self):
        data = sample(-1)
        data["points"] *= 2
        self.assertRaises(ValueError, validate, data)

    def test_step(self):
        data = sample(0)
        data["points"][0]["t"] = 123
        self.assertRaises(ValueError, validate, data)

    @unittest.skipUnless(
        os.getenv("CHRONOS_TEST_URL"), "requires disposable PostgreSQL"
    )
    def test_postgres(self):
        import psycopg

        with psycopg.connect(os.environ["CHRONOS_TEST_URL"]) as db:
            init(db)
            a = save(db, "first", sample(-1))
            b = save(db, "first", sample(2))
            self.assertGreater(b, a)
            self.assertEqual(fetch(db, "first", a), sample(-1))
            self.assertEqual(fetch(db, "first", b), sample(2))
            self.assertRaises(ValueError, fetch, db, "second", a)
            db.rollback()
