"""Public contract tests for sales_dashboard."""

import unittest
from copy import deepcopy

from solution import sales_dashboard


def entry(date, store, status, amount):
    return {"date": date, "store": store, "status": status, "amount": amount}


def row(store, current, previous, change, paid_count=0, mean_paid=None):
    """Expected amounts are in cents, including the change and mean."""
    return dict(store=store, current=current, previous=previous, change=change,
                paid_count=paid_count, mean_paid=mean_paid)


class SalesDashboardTests(unittest.TestCase):
    def check_dashboard(self, month, entries, expected):
        before = deepcopy(entries)
        result = sales_dashboard(entries, month)
        self.assertEqual(entries, before)
        self.assertIsInstance(result, list)
        self.assertEqual(result, expected)
        for record in result:
            self.assertIsInstance(record, dict)
            for key in ("current", "previous", "change", "paid_count", "mean_paid"):
                if record[key] is not None:
                    self.assertIs(type(record[key]), int, (record["store"], key))

    def test_empty_and_ignored_only(self):
        self.check_dashboard("2024-03", [], [])
        self.check_dashboard("2024-03", [
            entry("2024-02-29", "A", "pending", "1.00"),
            entry("2024-03-01", "B", "pending", "2.00"),
            entry("2024-01-31", "C", "paid", "3.00"),
            entry("2024-04-01", "D", "refunded", "4.00"),
            entry("2023-03-01", "E", "paid", "5.00"),
            entry("2023-02-28", "F", "refunded", "6.00"),
        ], [])

    def test_month_edges_refunds_and_paid_mean(self):
        self.check_dashboard("2024-03", [
            entry("2024-03-31", "A", "paid", "10.29"),
            entry("2024-02-01", "A", "paid", "9.50"),
            entry("2024-03-10", "A", "pending", "30.00"),
            entry("2024-02-29", "A", "refunded", "1.25"),
            entry("2024-03-01", "A", "refunded", "17.00"),
            entry("2024-02-10", "A", "pending", "0.99"),
            entry("2024-03-02", "A", "paid", "2.50"),
            entry("2024-04-01", "A", "paid", "3.00"),
        ], [row("A", -421, 825, -1246, 2, 640)])

    def test_january_rollover_and_first_supported_year(self):
        self.check_dashboard("0002-01", [
            entry("0001-12-31", "East", "paid", "0.10"),
            entry("0001-12-01", "East", "refunded", "2.00"),
            entry("0002-01-01", "East", "paid", "0.29"),
            entry("0002-01-31", "West", "refunded", "0.50"),
            entry("0002-12-01", "East", "paid", "9.00"),
            entry("0001-11-30", "West", "paid", "9.00"),
        ], [row("East", 29, -190, 219, 1, 29), row("West", -50, 0, -50)])

    def test_previous_only_sales_and_current_only_refunds(self):
        for month, previous_day in [
            ("2025-01", "2024-12-31"),
            ("2025-10", "2025-09-30"),
            ("2025-03", "2025-02-28"),
        ]:
            with self.subTest(month=month):
                self.check_dashboard(month, [
                    entry(month + "-01", "A", "refunded", "3.01"),
                    entry(previous_day, "B", "paid", "5.60"),
                    entry(month + "-02", "B", "pending", "1.00"),
                    entry(month + "-03", "C", "refunded", "0.29"),
                ], [
                    row("B", 0, 560, -560),
                    row("C", -29, 0, -29),
                    row("A", -301, 0, -301),
                ])

    def test_duplicates_and_maximum_values(self):
        entries = (
            [entry("9999-12-31", "X", "paid", "999999999.99") for _ in range(2)]
            + [entry("9999-11-30", "X", "paid", "0.01") for _ in range(3)]
            + [entry("9999-12-01", "X", "refunded", "0.50") for _ in range(2)]
            + [entry("9999-11-01", "X", "refunded", "1.00") for _ in range(2)]
        )
        self.check_dashboard("9999-12", entries, [
            row("X", 199_999_999_898, -197, 200_000_000_095, 2, 99_999_999_999),
        ])

    def test_zero_entries_are_counted(self):
        self.check_dashboard("2025-02", [
            entry("2025-02-01", "C", "paid", "0.00"),
            entry("2025-02-28", "B", "refunded", "0.00"),
            entry("2025-01-31", "A", "paid", "0.00"),
            entry("2025-01-01", "D", "refunded", "0.00"),
        ], [row("A", 0, 0, 0), row("B", 0, 0, 0),
            row("C", 0, 0, 0, 1, 0), row("D", 0, 0, 0)])

    def test_rounding_below_at_and_above_half_cent(self):
        for amounts, total, mean in [
            (["0.00", "0.00", "0.01"], 1, 0),
            (["0.00", "0.05"], 5, 3),
            (["0.01", "0.00", "0.01"], 2, 1),
            (["1.01", "1.00"], 201, 101),
        ]:
            with self.subTest(amounts=amounts):
                entries = [entry("2023-10-10", "A", "paid", a) for a in amounts]
                self.check_dashboard("2023-10", entries, [
                    row("A", total, 0, total, len(amounts), mean),
                ])

    def test_order_by_net_then_case_sensitive_name(self):
        self.check_dashboard("2024-07", [
            entry("2024-07-04", "a", "paid", "8.00"),
            entry("2024-07-01", "A", "paid", "2.00"),
            entry("2024-06-30", "B", "refunded", "0.99"),
            entry("2024-07-02", "Z", "paid", "2.00"),
            entry("2024-07-04", "a", "refunded", "6.00"),
            entry("2024-07-07", "C", "refunded", "0.01"),
            entry("2024-06-02", "Z", "paid", "9.00"),
            entry("2024-07-17", "z", "paid", "2.01"),
        ], [
            row("z", 201, 0, 201, 1, 201),
            row("A", 200, 0, 200, 1, 200),
            row("Z", 200, 900, -700, 1, 200),
            row("a", 200, 0, 200, 1, 800),
            row("B", 0, -99, 99),
            row("C", -1, 0, -1),
        ])


if __name__ == "__main__":
    unittest.main()
