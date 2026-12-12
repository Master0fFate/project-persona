"""Checkout regression tests. Run with python -m unittest test_subject."""

import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(
    tier="core", channel="web", regular_cents=0, sale_cents=0, excluded_cents=0,
    shipping_cents=0, offer="none", voucher_kind="gift", voucher_cents=0,
    days_left=0, point_balance=0, points_requested=0, bonus_day=False, birthday=False,
)
RESULT_FIELDS = (
    "coupon_cents", "voucher_used_cents", "shipping_credit_cents",
    "points_spent", "points_credit_cents", "amount_due_cents", "points_earned",
)


class EstimateAssertions(unittest.TestCase):
    def check_estimate(self, case, expected):
        self.assertEqual(len(expected), len(RESULT_FIELDS))
        actual = evaluate(case)
        self.assertIsInstance(actual, dict)
        self.assertDictEqual(actual, dict(zip(RESULT_FIELDS, expected)))
        for key, value in actual.items():
            self.assertIs(type(value), int, key)  # Reject booleans and whole floats.


class CheckoutTests(EstimateAssertions):
    def test_delivery_before_redemption_and_earnings_after(self):
        # The coupon leaves exactly 5000 for delivery. Points leave 2500 for the birthday.
        case = dict(BASE, tier="plus", channel="app", regular_cents=3800, sale_cents=2000,
                    excluded_cents=222, shipping_cents=1200, offer="app8", voucher_kind="promo",
                    voucher_cents=500, point_balance=7000, points_requested=5000,
                    birthday=True, bonus_day=True)
        self.check_estimate(case, (800, 0, 995, 5000, 2500, 2927, 175))

    def test_rejected_coupon_permits_promo_then_points_pay_sale(self):
        case = dict(BASE, tier="premier", channel="app", regular_cents=11, sale_cents=3989,
                    shipping_cents=995, offer="app8", voucher_kind="promo", voucher_cents=500,
                    point_balance=5000, points_requested=2001, birthday=True)
        self.check_estimate(case, (0, 11, 995, 2000, 1000, 2989, 264))

    def test_service_preserves_earnings_and_leaves_excluded_goods_unpaid(self):
        # A half-cent discount rounds up, leaving exactly 3000 for the app award.
        case = dict(BASE, tier="premier", channel="app", regular_cents=3530, sale_cents=399,
                    excluded_cents=99, shipping_cents=1200, offer="club15",
                    voucher_kind="service", voucher_cents=50000, point_balance=199,
                    points_requested=100000, bonus_day=True, birthday=True)
        self.check_estimate(case, (530, 3399, 1200, 0, 0, 99, 421))

    def test_guest_can_use_save10_and_expired_gift(self):
        case = dict(BASE, tier="guest", channel="app", regular_cents=3005, sale_cents=1995,
                    excluded_cents=99, shipping_cents=1200, offer="save10", days_left=-30,
                    voucher_cents=50000, point_balance=10000, points_requested=10000,
                    bonus_day=True, birthday=True)
        self.check_estimate(case, (301, 5998, 0, 0, 0, 0, 0))


class ApprovedExamples(EstimateAssertions):
    """Frozen examples from the approved checkout.

    Each group starts with BASE and overrides the fields in "given".
    Each row pairs the inputs listed in "vary" with outputs in RESULT_FIELDS order.
    To add a boundary, append a row with independently approved totals.
    """

    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("checkout.json")
        cls.examples = json.loads(path.read_text(encoding="utf-8"))

    def check_groups(self, rule):
        for group in self.examples[rule]:
            base = dict(BASE, **group["given"])
            fields = group["vary"]
            for values, expected in group["rows"]:
                self.assertEqual(len(values), len(fields))
                changes = dict(zip(fields, values))
                with self.subTest(scenario=group["scenario"], **changes):
                    self.check_estimate(dict(base, **changes), expected)

    def test_coupon_boundaries(self):
        self.check_groups("coupons")

    def test_promo_eligibility(self):
        self.check_groups("promo")

    def test_shipping_thresholds_and_caps(self):
        self.check_groups("delivery")

    def test_redemption_blocks_and_allocation(self):
        self.check_groups("redemption")

    def test_tender_limits_and_expiry(self):
        self.check_groups("payment")

    def test_earning_thresholds_and_stacking(self):
        self.check_groups("awards")

    def test_program_combinations(self):
        self.check_groups("combinations")


if __name__ == "__main__":
    unittest.main()
