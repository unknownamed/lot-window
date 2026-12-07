from datetime import date
import unittest
from lot_window import plan, SNAPSHOT


class Expiry(unittest.TestCase):
    def lot(self, id, expires, count=10, reserved=0):
        return dict(lot=id, expires=expires, on_hand=count, reserved=reserved)

    def test_stable_tie_break(self):
        a = self.lot("a", "2027-01-02")
        b = self.lot("b", "2027-01-02")
        self.assertEqual(
            [("a", 10), ("b", 2)],
            [(r["lot"], r["units"]) for r in plan([b, a], SNAPSHOT, 12)["picks"]],
        )

    def test_hold_inclusive_unknown_and_expired(self):
        lots = [
            self.lot("21", "2027-01-01"),
            self.lot("unknown", None),
            self.lot("old", "2026-12-10"),
            self.lot("22", "2027-01-02"),
        ]
        report = plan(lots, SNAPSHOT, 12)
        self.assertEqual(
            (10, 30, 2), (report["filled"], report["held"], report["shortage"])
        )

    def test_reserved_stock_never_picked(self):
        p = plan(
            [self.lot("a", "2027-02-15", 5, 12), self.lot("b", "2027-02-11", 9, 6)],
            SNAPSHOT,
            6,
        )
        self.assertEqual((3, 3, 3), (p["filled"], p["eligible"], p["shortage"]))

    def test_bad_arguments(self):
        for q in (-1, 0, True, 1.5, 1000001):
            with self.assertRaises(ValueError):
                plan([], SNAPSHOT, q)
        for d in (date(2026, 12, 10), date(2027, 2, 1)):
            with self.assertRaises(ValueError):
                plan([], d, 1)

    def test_empty_stock(self):
        self.assertEqual(8, plan([], SNAPSHOT, 8)["shortage"])


if __name__ == "__main__":
    unittest.main()
