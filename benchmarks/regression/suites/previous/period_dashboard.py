"""Public contract tests for the monthly sales dashboard."""

import unittest
from copy import deepcopy

from solution import sales_dashboard


def entry(date, store, amount, status="paid"):
    return dict(date=date, store=store, amount=amount, status=status)


def row(store, current, previous, change, paid_count=0, mean_paid=None):
    """Expected amounts are in cents, including the independently checked change."""
    return dict(store=store, current=current, previous=previous, change=change,
                paid_count=paid_count, mean_paid=mean_paid)


class SalesDashboardTests(unittest.TestCase):
    def check_report(self, month, entries, expected):
        before = deepcopy(entries)
        result = sales_dashboard(entries, month)
        self.assertEqual(entries, before)
        self.assertIsInstance(result, list)
        self.assertEqual(result, expected)
        for record in result:
            self.assertIsInstance(record, dict)
            for field in ("current", "previous", "change", "paid_count", "mean_paid"):
                if field == "mean_paid" and record[field] is None:
                    continue
                self.assertIs(type(record[field]), int, (record["store"], field))

    def test_empty_and_ignored_only(self):
        self.check_report("2024-03", [], [])
        self.check_report("2024-03", [
            entry("2024-03-01", "A", "8.00", "pending"),
            entry("2024-02-29", "B", "9.00", "pending"),
            entry("2024-01-31", "C", "7.00"),
            entry("2024-04-01", "D", "2.00", "refunded"),
        ], [])

    def test_leap_month_boundaries_and_refund_timing(self):
        self.check_report("2024-03", [
            entry("2024-03-31", "A", "2.00", "refunded"),
            entry("2024-02-01", "A", "1.00"),
            entry("2024-02-29", "A", "2.00"),
            entry("2024-02-28", "A", "1.50", "refunded"),
            entry("2024-03-01", "A", "1.15"),
            entry("2024-03-07", "A", "0.29"),
            entry("2024-01-31", "A", "9.00"),
            entry("2024-04-01", "A", "8.00", "refunded"),
            entry("2024-02-05", "A", "7.00", "pending"),
            entry("2024-03-10", "A", "6.00", "pending"),
        ], [row("A", -56, 150, -206, 2, 72)])

    def test_year_rollover_and_same_month_in_other_years(self):
        for prior, year in (("0001", "0002"), ("2024", "2025")):
            with self.subTest(year=year):
                self.check_report(year + "-01", [
                    entry(prior + "-12-31", "X", "5.03"),
                    entry(year + "-01-01", "X", "3.01", "refunded"),
                    entry(prior + "-01-01", "X", "8.00"),
                    entry(year + "-12-31", "X", "9.00"),
                    entry(prior + "-12-01", "Y", "2.50", "refunded"),
                ], [row("Y", 0, -250, 250), row("X", -301, 503, -804)])

    def test_sort_by_current_net_then_case_sensitive_name(self):
        self.check_report("2023-10", [
            entry("2023-10-11", "a", "9.00"),
            entry("2023-10-02", "a", "7.00", "refunded"),
            entry("2023-09-10", "a", "5.00"),
            entry("2023-10-08", "B", "2.00"),
            entry("2023-10-31", "A", "2.00"),
            entry("2023-09-11", "A", "1.00"),
            entry("2023-09-01", "C", "8.00"),
            entry("2023-10-29", "D", "4.00", "refunded"),
            entry("2023-10-30", "E", "1.00", "refunded"),
            entry("2023-10-07", "Z", "3.00"),
        ], [
            row("Z", 300, 0, 300, 1, 300),
            row("A", 200, 100, 100, 1, 200),
            row("B", 200, 0, 200, 1, 200),
            row("a", 200, 500, -300, 1, 900),
            row("C", 0, 800, -800),
            row("E", -100, 0, -100),
            row("D", -400, 0, -400),
        ])

    def test_zero_entries_and_canceled_net_still_create_rows(self):
        self.check_report("2021-06", [
            entry("2021-06-01", "D", "0.00", "refunded"),
            entry("2021-06-01", "C", "0.00"),
            entry("2021-05-01", "B", "0.00"),
            entry("2021-06-01", "A", "0.01"),
            entry("2021-06-02", "A", "0.01", "refunded"),
        ], [row("A", 0, 0, 0, 1, 1), row("B", 0, 0, 0),
            row("C", 0, 0, 0, 1, 0), row("D", 0, 0, 0)])

    def test_duplicates_and_maximum_amount(self):
        sale = entry("9999-12-31", "X", "999999999.99")
        refund = entry("9999-12-31", "X", "000000000.05", "refunded")
        previous = entry("9999-11-30", "X", "0.29")
        self.check_report("9999-12", [
            sale, sale.copy(), refund, previous, refund.copy(), previous.copy(),
        ], [row("X", 199_999_999_988, 58, 199_999_999_930, 2, 99_999_999_999)])

    def test_reuse_entries_across_consecutive_reports(self):
        refund = entry("2025-12-01", "South", "0.35", "refunded")
        entries = [
            entry("2026-01-31", "South", "1.25"),
            refund, refund,
            entry("2025-11-30", "South", "0.50"),
            entry("2025-12-31", "South", "0.10"),
        ]
        self.check_report("2025-12", entries, [row("South", -60, 50, -110, 1, 10)])
        self.check_report("2026-01", entries, [row("South", 125, -60, 185, 1, 125)])

    def test_paid_mean_rounds_to_nearest_cent_with_ties_up(self):
        cases = [
            (["0.00", "0.01"], 1, 1),
            (["1.02", "1.03"], 205, 103),
            (["0.01", "0.02"], 3, 2),
            (["1.00", "1.00", "1.01"], 301, 100),
            (["1.00", "1.01", "1.01"], 302, 101),
        ]
        for amounts, total, mean in cases:
            with self.subTest(amounts=amounts):
                entries = [entry("2020-02-29", "S", value) for value in amounts]
                self.check_report("2020-02", entries, [
                    row("S", total, 0, total, len(amounts), mean),
                ])


if __name__ == "__main__":
    unittest.main()
