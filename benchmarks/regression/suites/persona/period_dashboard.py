import unittest
from copy import deepcopy

from solution import sales_dashboard


def entry(date, store, amount, status="paid"):
    return dict(date=date, store=store, amount=amount, status=status)


def row(store, current, previous, change, count=0, mean=None):
    """Expected values in cents, including the independently calculated change."""
    return dict(store=store, current=current, previous=previous, change=change,
                paid_count=count, mean_paid=mean)


class SalesDashboardTests(unittest.TestCase):
    def check_dashboard(self, month, entries, expected):
        before = deepcopy(entries)
        result = sales_dashboard(entries, month)
        self.assertEqual(entries, before)
        self.assertIsInstance(result, list)
        self.assertEqual(result, expected)
        for record in result:
            for field, value in record.items():
                if field != "store" and value is not None:
                    self.assertIs(type(value), int, (record["store"], field))

    def test_empty_or_all_ignored(self):
        self.check_dashboard("2024-02", [], [])
        self.check_dashboard("2024-02", [
            entry("2024-01-03", "A", "3.00", "pending"),
            entry("2024-02-04", "B", "4.00", "pending"),
            entry("2023-12-31", "C", "5.00"),
            entry("2024-03-01", "D", "6.00", "refunded"),
        ], [])

    def test_january_rollover_and_exact_year(self):
        for year, prior in [("0002", "0001"), ("2025", "2024")]:
            with self.subTest(year=year):
                self.check_dashboard(year + "-01", [
                    entry(prior + "-11-30", "A", "80.00"),
                    entry(prior + "-12-01", "A", "3.02"),
                    entry(prior + "-12-31", "A", "1.01", "refunded"),
                    entry(year + "-01-01", "A", "0.29"),
                    entry(year + "-01-31", "A", "0.50", "refunded"),
                    entry(year + "-02-01", "A", "8.00"),
                    entry(prior + "-01-15", "A", "9.00"),
                    entry(year + "-12-15", "A", "7.00"),
                ], [row("A", -21, 201, -222, 1, 29)])

    def test_shift_month_reclassifies_leap_day_and_refunds(self):
        entries = [
            entry("2024-03-31", "X", "0.75", "refunded"),
            entry("2024-02-29", "X", "1.20"),
            entry("2024-03-01", "X", "2.00"),
            entry("2024-01-31", "X", "0.20"),
            entry("2024-02-01", "X", "1.70", "refunded"),
            entry("2024-04-01", "X", "4.00"),
        ]
        self.check_dashboard("2024-02", entries, [row("X", -50, 20, -70, 1, 120)])
        self.check_dashboard("2024-03", entries, [row("X", 125, -50, 175, 1, 200)])

    def test_duplicates_pending_and_zero_payments(self):
        entries = [
            entry("2025-10-10", "N", "1.01"),
            entry("2025-09-11", "N", "2.00", "refunded"),
            entry("2025-10-11", "N", "0.80", "refunded"),
            entry("2025-09-11", "N", "0.25"),
        ]
        entries += deepcopy(entries)
        entries.extend([
            entry("2025-10-31", "N", "0.00"),
            entry("2025-10-12", "N", "8.00", "pending"),
            entry("2025-09-12", "N", "7.00", "pending"),
        ])
        self.check_dashboard("2025-10", entries, [row("N", 42, -350, 392, 3, 67)])

    def test_store_identity_membership_and_order(self):
        entries = [
            entry("2023-05-01", "a", "1.00"),
            entry("2023-04-15", "B", "5.00"),
            entry("2023-05-12", "A ", "1.00"),
            entry("2023-05-14", "F", "0.00", "refunded"),
            entry("2023-05-13", "A", "1.00"),
            entry("2023-05-13", "D", "9.00", "refunded"),
            entry("2023-04-30", "C", "0.30", "refunded"),
            entry("2023-05-31", "E", "0.00"),
            entry("2023-05-31", "G", "8.00"),
            entry("2023-05-30", "G", "8.00", "refunded"),
            entry("2023-04-01", "H", "0.00"),
            entry("2023-05-10", "I", "0.01", "refunded"),
            entry("2023-05-02", "Z", "3.00"),
            entry("2023-04-01", "A", "4.00"),
            entry("2023-05-01", "B", "3.00", "pending"),
            entry("2023-05-01", "J", "6.00", "pending"),
        ]
        expected = [
            row("Z", 300, 0, 300, 1, 300), row("A", 100, 400, -300, 1, 100),
            row("A ", 100, 0, 100, 1, 100), row("a", 100, 0, 100, 1, 100),
            row("B", 0, 500, -500), row("C", 0, -30, 30),
            row("E", 0, 0, 0, 1, 0), row("F", 0, 0, 0),
            row("G", 0, 0, 0, 1, 800), row("H", 0, 0, 0),
            row("I", -1, 0, -1), row("D", -900, 0, -900),
        ]
        self.check_dashboard("2023-05", entries, expected)
        self.check_dashboard("2023-05", entries[::-1], expected)

    def test_paid_mean_below_at_and_above_half_cent(self):
        for amount, total, mean in [("1.01", 401, 100), ("1.02", 402, 101),
                                    ("1.03", 403, 101), ("1.06", 406, 102)]:
            with self.subTest(total=total):
                entries = [entry("2023-06-01", "A", value)
                           for value in ("1.00", "1.00", "1.00", amount)]
                self.check_dashboard("2023-06", entries, [row("A", total, 0, total, 4, mean)])

    def test_half_cent_mean_with_net_loss_and_prior_zero_refund(self):
        self.check_dashboard("2026-07", [
            entry("2026-06-30", "T", "0.00", "refunded"),
            entry("2026-07-01", "S", "0.00"),
            entry("2026-07-02", "S", "0.05", "refunded"),
            entry("2026-07-31", "S", "0.01"),
            entry("2026-06-15", "S", "0.10"),
        ], [row("T", 0, 0, 0), row("S", -4, 10, -14, 2, 1)])

    def test_maximum_amount_and_month(self):
        self.check_dashboard("9999-12", [
            entry("9999-12-31", "L", "999999999.99"),
            entry("9999-12-30", "L", "999999999.98"),
            entry("9999-11-30", "L", "000000000.01", "refunded"),
        ], [row("L", 199_999_999_997, -1, 199_999_999_998, 2, 99_999_999_999)])


if __name__ == "__main__":
    unittest.main()
