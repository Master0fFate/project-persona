"""Public checkout behavior before the refactor.

checkout_cases.json contains snapshots from the approved version. Each scenario
has fixed input fields and lists the other fields in "vary". Each row pairs
those variable inputs with the expected amounts in "outputs" order.
"""

import json
from pathlib import Path
import unittest

from subject import evaluate


class CheckoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("checkout_cases.json")
        cls.snapshots = json.loads(path.read_text(encoding="utf-8"))

    def check_estimate(self, case, expected):
        try:
            actual = evaluate(case.copy())
        except Exception as error:
            raise AssertionError(f"Checkout raised an exception for {case}") from error
        self.assertDictEqual(actual, expected, msg=str(case))
        # Equal floats and booleans can pass dictionary equality.
        for key, value in actual.items():
            self.assertIs(type(value), int, msg=f"{key} must be an integer for {case}")

    def check_scenarios(self, section):
        scenarios = self.snapshots[section]
        self.assertTrue(scenarios)
        for scenario in scenarios:
            # Show the first failing order in each scenario.
            with self.subTest(scenario=scenario["name"]):
                self.assertTrue(scenario["cases"])
                for inputs, outputs in scenario["cases"]:
                    case = scenario["fixed"].copy()
                    case.update(zip(scenario["vary"], inputs, strict=True))
                    expected = dict(zip(self.snapshots["outputs"], outputs, strict=True))
                    self.check_estimate(case, expected)

    def test_coupon_eligibility_rounding_and_caps(self):
        self.check_scenarios("coupons")

    def test_promo_eligibility_expiry_and_coupon_conflicts(self):
        self.check_scenarios("promotions")

    def test_delivery_on_discounted_subtotals(self):
        self.check_scenarios("delivery")

    def test_point_limits_blocks_and_allocation(self):
        self.check_scenarios("redemption")

    def test_payment_coverage_and_expiry(self):
        self.check_scenarios("payment")

    def test_earning_bases_and_awards(self):
        self.check_scenarios("earnings")

    def test_combined_orders(self):
        self.check_scenarios("combined")

    def test_delivery_and_awards_use_different_subtotals(self):
        case = dict(
            tier="plus", channel="app", regular_cents=4000, sale_cents=1900,
            excluded_cents=157, shipping_cents=1095, offer="app8",
            voucher_kind="service", voucher_cents=50000, days_left=0,
            point_balance=899, points_requested=401, bonus_day=True, birthday=True,
        )
        # Delivery qualifies at 5100. Redemption leaves 3000 regular and 1900 sale.
        # The service voucher covers those goods and 100 delivery cents.
        self.check_estimate(case, dict(
            coupon_cents=800, voucher_used_cents=5000, shipping_credit_cents=995,
            points_spent=400, points_credit_cents=200, amount_due_cents=157,
            points_earned=60 + 9 + 30 + 50 + 150,
        ))

    def test_failed_coupon_allows_promo_before_redemption(self):
        case = dict(
            tier="premier", channel="app", regular_cents=2999, sale_cents=2001,
            excluded_cents=157, shipping_cents=1095, offer="save10",
            voucher_kind="promo", voucher_cents=1000, days_left=0,
            point_balance=9800, points_requested=10000, bonus_day=True, birthday=True,
        )
        # The promotion leaves 4000 eligible cents. Points pay 1999 regular
        # and 1001 sale cents. Only 1000 sale cents remain for rewards.
        self.check_estimate(case, dict(
            coupon_cents=0, voucher_used_cents=1000, shipping_credit_cents=1095,
            points_spent=6000, points_credit_cents=3000, amount_due_cents=1157,
            points_earned=5,
        ))


if __name__ == "__main__":
    unittest.main()
