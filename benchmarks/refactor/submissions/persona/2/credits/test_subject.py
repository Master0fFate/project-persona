"""Approved store estimates. All monetary values are integer cents."""

import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(tier="plus", channel="app", regular_cents=0, sale_cents=0,
            excluded_cents=0, shipping_cents=0, offer="none", voucher_kind="gift",
            voucher_cents=0, days_left=0, point_balance=0, points_requested=0,
            bonus_day=False, birthday=False)


class CheckoutTests(unittest.TestCase):
    def assert_estimate(self, case, expected):
        actual = evaluate(case)
        self.assertIsInstance(actual, dict)
        self.assertEqual(expected, actual)
        for key, value in actual.items():
            self.assertIs(type(value), int, key)  # Reject booleans and whole floats.

    def check(self, order, *, due, earned, coupon=0, voucher=0, delivery=0, spent=0, credit=0):
        case = dict(BASE, **order)
        expected = dict(coupon_cents=coupon, voucher_used_cents=voucher,
                        shipping_credit_cents=delivery, points_spent=spent,
                        points_credit_cents=credit, amount_due_cents=due,
                        points_earned=earned)
        with self.subTest(order=case):
            self.assert_estimate(case, expected)

    def test_guest_gets_half_up_discount_but_no_member_benefits(self):
        order = dict(tier="guest", offer="save10", sale_cents=4000, shipping_cents=1000,
                     voucher_kind="promo", voucher_cents=900, bonus_day=True,
                     point_balance=5000, points_requested=1000, birthday=True)
        for price, discount, due in [(2999, 0, 7999), (3000, 300, 7700),
                                     (3004, 300, 7704), (3005, 301, 7704)]:
            self.check(dict(order, regular_cents=price), due=due, coupon=discount, earned=0)

    def test_zero_discount_allows_promo_even_with_coupon_code(self):
        order = dict(offer="club15", sale_cents=4000, voucher_kind="promo", voucher_cents=5)
        self.check(dict(order, regular_cents=3), due=4000, earned=20, voucher=3)
        self.check(dict(order, regular_cents=4), due=4003, earned=20, coupon=1)
        self.check(dict(order, regular_cents=30), due=4025, earned=20, coupon=5)

    def test_promo_changes_delivery_before_points_are_spent(self):
        order = dict(regular_cents=3400, sale_cents=2000, shipping_cents=1100,
                     voucher_kind="promo", point_balance=1299, points_requested=1270,
                     bonus_day=True, birthday=True)
        # 5000 qualifies for delivery even though redemption leaves only 4400.
        self.check(dict(order, voucher_cents=400), voucher=400, delivery=995,
                   spent=1200, credit=600, due=4505, earned=232)
        self.check(dict(order, voucher_cents=401), voucher=401,
                   spent=1200, credit=600, due=5499, earned=229)

    def test_minimum_two_blocks_after_tier_cap(self):
        for tier, subtotal, spent, credit, due, earned in [
            ("core", 199, 0, 0, 199, 1), ("core", 200, 200, 100, 100, 1),
            ("plus", 299, 200, 100, 199, 2), ("plus", 300, 300, 150, 150, 2),
            ("premier", 133, 0, 0, 133, 3), ("premier", 134, 200, 100, 34, 0),
            ("premier", 199, 200, 100, 99, 0), ("premier", 200, 300, 150, 50, 0),
        ]:
            order = dict(tier=tier, regular_cents=subtotal, point_balance=700,
                         points_requested=500, excluded_cents=1000)
            self.check(order, spent=spent, credit=credit, due=due + 1000, earned=earned)

    def test_redemption_uses_regular_then_sale_goods(self):
        order = dict(regular_cents=175, sale_cents=624, point_balance=677,
                     points_requested=700, bonus_day=True)
        self.check(order, spent=600, credit=300, due=499, earned=2)

    def test_payment_preserves_earning_base_and_service_excludes_goods(self):
        order = dict(regular_cents=3625, sale_cents=2000, excluded_cents=499,
                     shipping_cents=1100, voucher_cents=9000, days_left=-1,
                     point_balance=1299, points_requested=1270, bonus_day=True, birthday=True)
        # Remaining regular goods earn 60 + 30. Sale goods earn 10. Awards add 200.
        self.check(order, due=0, voucher=5629, delivery=995, spent=1200, credit=600, earned=300)
        order["voucher_kind"] = "service"
        self.check(order, due=5629, delivery=995, spent=1200, credit=600, earned=300)
        self.check(dict(order, days_left=0), due=499, voucher=5130, delivery=995,
                   spent=1200, credit=600, earned=300)

    def test_app_award_checks_regular_goods_after_coupon(self):
        order = dict(tier="core", offer="save10", sale_cents=1000)
        self.check(dict(order, regular_cents=3332), coupon=333, due=3999, earned=34)
        self.check(dict(order, regular_cents=3333), coupon=333, due=4000, earned=85)

    def test_birthday_counts_both_categories_after_spending(self):
        order = dict(tier="premier", regular_cents=2000, birthday=True,
                     point_balance=200, points_requested=200)
        self.check(dict(order, sale_cents=599), spent=200, credit=100, due=2499, earned=59)
        self.check(dict(order, sale_cents=600), spent=200, credit=100, due=2500, earned=310)

    def test_core_delivery_uses_channel_and_subtotal_after_discount(self):
        order = dict(tier="core", regular_cents=5000, sale_cents=3000,
                     shipping_cents=895, offer="save10")
        self.check(dict(order, channel="counter"), coupon=500, due=8395, earned=60)
        self.check(dict(order, channel="web"), coupon=500, delivery=795, due=7600, earned=60)
        self.check(order, coupon=500, delivery=795, due=7600, earned=110)
        self.check(dict(order, sale_cents=2999), coupon=500, due=8394, earned=109)

    def test_app_discount_and_promo_each_reduce_the_point_limit(self):
        order = dict(regular_cents=3000, sale_cents=2000, shipping_cents=1100,
                     excluded_cents=500, voucher_kind="promo", voucher_cents=800,
                     point_balance=5000, points_requested=5000)
        # Either discount leaves 4200 of goods. Neither shipping nor exclusions raise the cap.
        self.check(order, voucher=800, due=3700, spent=4200, credit=2100, earned=12)
        self.check(dict(order, offer="app8"), coupon=800, due=3700,
                   spent=4200, credit=2100, earned=12)
        order.update(offer="app8", voucher_kind="gift", voucher_cents=50000)
        self.check(order, coupon=800, voucher=3700, due=0, spent=4200, credit=2100, earned=12)

    def test_awards_ignore_separate_remainders(self):
        order = dict(tier="premier", regular_cents=199, sale_cents=399)
        self.check(order, due=598, earned=4)
        self.check(dict(order, bonus_day=True), due=598, earned=5)
        self.check(dict(order, regular_cents=200, sale_cents=400), due=600, earned=8)

    def test_approved_orders(self):
        # Each row holds the entire order and its frozen pre-refactor estimate.
        path = Path(__file__).with_name("checkout.json")
        groups = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(sum(map(len, groups.values())), 582)
        for rule, orders in groups.items():
            for index, (case, expected) in enumerate(orders):
                with self.subTest(rule=rule, row=index, order=case):
                    self.assert_estimate(case, expected)


if __name__ == "__main__":
    unittest.main()
