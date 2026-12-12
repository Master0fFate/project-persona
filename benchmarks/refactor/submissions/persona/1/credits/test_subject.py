"""Checkout contract examples and frozen input/output pairs from the approved version."""
import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(tier="guest", channel="counter", regular_cents=0, sale_cents=0,
            excluded_cents=0, shipping_cents=0, offer="none", voucher_kind="gift",
            voucher_cents=0, days_left=0, point_balance=0, points_requested=0,
            bonus_day=False, birthday=False)


def receipt(due, *, coupon=0, voucher=0, delivery=0, spent=0, credit=0, earned=0):
    return dict(amount_due_cents=due, coupon_cents=coupon, voucher_used_cents=voucher,
                shipping_credit_cents=delivery, points_spent=spent,
                points_credit_cents=credit, points_earned=earned)


class CheckoutTests(unittest.TestCase):
    def check(self, expected, **fields):
        case = {**BASE, **fields}
        with self.subTest(case=case):
            result = evaluate(case)
            self.assertIsInstance(result, dict)
            self.assertEqual(expected, result)
            for key, value in result.items():
                self.assertIs(type(value), int, key)  # Reject bool and integral floats.

    def test_save10_regular_threshold_half_cent_and_cap(self):
        for regular, coupon, due in [(2999, 0, 4000), (3000, 300, 3701),
                                     (3004, 300, 3705), (3005, 301, 3705),
                                     (18005, 1800, 17206)]:
            self.check(receipt(due, coupon=coupon), regular_cents=regular,
                       sale_cents=1001, offer="save10")

    def test_club_discount_rounds_half_up_before_earning(self):
        self.check(receipt(2575, coupon=455, earned=50),
                   regular_cents=3030, tier="plus", offer="club15")

    def test_unused_coupon_allows_promo_before_delivery(self):
        order = dict(tier="plus", sale_cents=3000, shipping_cents=1200,
                     voucher_kind="promo", offer="save10")
        self.check(receipt(5205, voucher=999, delivery=995, earned=55),
                   **order, regular_cents=2999, voucher_cents=999)
        self.check(receipt(6199, voucher=1000, earned=53),
                   **order, regular_cents=2999, voucher_cents=1000)
        self.check(receipt(5905, coupon=300, delivery=995, earned=69),
                   **order, regular_cents=3000, voucher_cents=1000)

    def test_core_app_order_at_two_thresholds(self):
        # 7500 qualifies for delivery. Spending points leaves 3000 regular cents.
        # Service payment leaves excluded goods due and preserves all awards.
        self.check(receipt(17, coupon=800, voucher=5700, delivery=795,
                           spent=4000, credit=2000, earned=272),
                   tier="core", channel="app", regular_cents=5800, sale_cents=2500,
                   offer="app8", excluded_cents=17, shipping_cents=995,
                   point_balance=4199, points_requested=4000, bonus_day=True,
                   birthday=True, voucher_kind="service", voucher_cents=7000)

    def test_two_blocks_must_fit_after_percentage_limit(self):
        for tier, minimum in [("core", 200), ("plus", 200), ("premier", 134)]:
            order = dict(tier=tier, sale_cents=minimum - 1, point_balance=500,
                         points_requested=500, excluded_cents=501, shipping_cents=0)
            self.check(receipt(500 + minimum), **order)
            order["sale_cents"] = minimum
            self.check(receipt(401 + minimum, spent=200, credit=100), **order)

    def test_point_payment_overflows_from_regular_to_sale(self):
        self.check(receipt(549, spent=400, credit=200, earned=2),
                   tier="core", regular_cents=140, sale_cents=609, bonus_day=True,
                   point_balance=499, points_requested=500)

    def test_earning_thresholds_after_points(self):
        order = dict(channel="app", birthday=True, point_balance=200, points_requested=200)
        for tier, regular, sale, bonus, due, earned in [
                ("premier", 3099, 99, True, 3098, 366),
                ("premier", 3100, 99, True, 3099, 420),
                ("plus", 2399, 200, False, 2499, 45),
                ("plus", 2400, 200, False, 2500, 197)]:
            self.check(receipt(due, spent=200, credit=100, earned=earned),
                       **order, tier=tier, regular_cents=regular, sale_cents=sale,
                       bonus_day=bonus)

    def test_service_expiry_and_gift_coverage_for_guests(self):
        order = dict(regular_cents=3000, sale_cents=301, excluded_cents=500,
                     shipping_cents=200, voucher_cents=5000, point_balance=4000,
                     points_requested=4000, birthday=True, bonus_day=True, channel="app")
        self.check(receipt(4001), **order, voucher_kind="service", days_left=-1)
        self.check(receipt(500, voucher=3501), **order, voucher_kind="service", days_left=0)
        self.check(receipt(0, voucher=4001), **order, voucher_kind="gift", days_left=-30)

    def test_delivery_cap_and_channel_after_save10(self):
        for tier, regular, channel, threshold, cap in [
                ("core", 8000, "web", 7500, 795),
                ("core", 8000, "app", 7500, 795),
                ("core", 8000, "counter", 7500, 0),
                ("plus", 5000, "counter", 5000, 995),
                ("plus", 5000, "web", 5000, 995)]:
            sale = 300 if tier == "core" else 500
            coupon = 800 if tier == "core" else 500
            earned = 73 if tier == "core" else 92
            if channel == "app":
                earned += 50
            order = dict(tier=tier, channel=channel, regular_cents=regular, offer="save10")
            for fee in (1, 794, 795, 796, 994, 995, 996):
                self.check(receipt(threshold - 1 + fee, coupon=coupon, earned=earned),
                           **order, sale_cents=sale - 1, shipping_cents=fee)
                delivery = min(cap, fee)
                self.check(receipt(threshold + fee - delivery, coupon=coupon,
                                   delivery=delivery, earned=earned),
                           **order, sale_cents=sale, shipping_cents=fee)

    def test_promo_valid_today_and_limited_to_regular_goods(self):
        order = dict(tier="premier", regular_cents=199, shipping_cents=1500,
                     voucher_kind="promo", voucher_cents=999)
        self.check(receipt(3999, delivery=1500, earned=22), **order, sale_cents=3800)
        self.check(receipt(4000, delivery=1500, earned=22), **order, sale_cents=3801,
                   days_left=-1)
        self.check(receipt(3801, voucher=199, delivery=1500, earned=19), **order,
                   sale_cents=3801, days_left=0)

    def test_approved_orders(self):
        # Keep each order and its full receipt on one line for review.
        path = Path(__file__).with_name("approved.json")
        orders = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(orders)
        for line, (case, expected) in enumerate(orders, start=2):
            with self.subTest(line=line):
                self.check(expected, **case)


if __name__ == "__main__":
    unittest.main()
