"""Public contract tests for order pricing. All prices are in cents."""

import unittest
from copy import deepcopy

from solution import price_order


def item(price, quantity=1, clearance=False):
    return {"unit_cents": price, "quantity": quantity, "clearance": clearance}


def breakdown(subtotal, tax, total, *, bulk=0, loyalty=0, coupon=0, shipping=0):
    return dict(subtotal=subtotal, bulk=bulk, loyalty=loyalty, coupon=coupon,
                shipping=shipping, tax=tax, total=total)


class PriceOrderTests(unittest.TestCase):
    def check_price(self, items, expected, *, member=False, coupon=0, delivery="pickup"):
        before = deepcopy(items)
        actual = price_order(items, member, coupon, delivery)
        self.assertEqual(items, before)
        self.assertIsInstance(actual, dict)
        self.assertEqual(actual, expected)
        for key, amount in actual.items():
            self.assertIs(type(amount), int, key)

    def test_bulk_counts_units_across_lines(self):
        for quantities in [(3,), (2, 1), (1, 1, 1)]:
            with self.subTest(quantities=quantities):
                self.check_price([item(1005, q) for q in quantities],
                                 breakdown(3015, 224, 2937, bulk=302))

    def test_two_full_price_units_get_no_discount(self):
        self.check_price([item(2500, 2)], breakdown(5000, 413, 5413),
                         delivery="standard")

    def test_bulk_rounds_once_for_the_whole_order(self):
        self.check_price([item(1004, 2), item(1006)],
                         breakdown(3014, 224, 2937, bulk=301))
        self.check_price([item(5, 4)], breakdown(20, 1, 19, bulk=2))

    def test_clearance_does_not_count_toward_bulk(self):
        self.check_price([item(1200, 2), item(800, 4, True)],
                         breakdown(5600, 439, 5759, loyalty=280), member=True)
        self.check_price([item(1700, 3, True)],
                         breakdown(5100, 400, 5745, loyalty=255, shipping=500),
                         member=True, delivery="standard")

    def test_loyalty_rounds_once_after_combining_lines(self):
        for price, loyalty in [(9, 0), (10, 1), (11, 1)]:
            with self.subTest(price=price):
                self.check_price([item(5), item(price - 5, clearance=True)],
                                 breakdown(price, 1, price - loyalty + 1, loyalty=loyalty),
                                 member=True)

    def test_mixed_order_discount_sequence(self):
        # Regular goods cost 3015. After bulk, loyalty applies to 2713 + 1017.
        items = [item(339, 3, True), item(1009), item(1003, 2)]
        self.check_price(items, breakdown(4032, 182, 3582, bulk=302, loyalty=187,
                                          coupon=1343, shipping=1200),
                         member=True, coupon=1343, delivery="express")

    def test_loyalty_uses_rounded_bulk_and_repricing_is_independent(self):
        # Bulk rounds from 301.4 to 301, so the loyalty base is exactly 3730.
        items = [item(1004, 2), item(339, 3, True), item(1006)]
        self.check_price(items, breakdown(4031, 292, 3835, bulk=301, loyalty=187),
                         member=True)
        self.check_price(items, breakdown(4031, 308, 4038, bulk=301))

    def test_coupon_cap_and_shipping_on_discounted_goods(self):
        for offered, used, delivery, shipping, total in [
            (3542, 3542, "pickup", 0, 1),
            (3543, 3543, "standard", 500, 500),
            (3600, 3543, "express", 1200, 1200),
            (9999, 3543, "pickup", 0, 0),
        ]:
            with self.subTest(offered=offered, delivery=delivery):
                items = [item(1003, 2), item(1009), item(339, 3, True)]
                self.check_price(items, breakdown(4032, 0, total, bulk=302, loyalty=187,
                                                  coupon=used, shipping=shipping),
                                 member=True, coupon=offered, delivery=delivery)

    def test_oversized_coupon_does_not_cover_standard_shipping(self):
        self.check_price([item(6000)], breakdown(6000, 0, 500, coupon=6000, shipping=500),
                         coupon=7000, delivery="standard")

    def test_shipping_threshold_after_all_discounts(self):
        # Net goods before coupon are 5130. Test one cent either side of 5000.
        for delivery, coupon, shipping, tax, total in [
            ("standard", 131, 500, 412, 5911),
            ("standard", 130, 0, 413, 5413),
            ("standard", 129, 0, 413, 5414),
            ("express", 131, 1200, 412, 6611),
            ("express", 130, 700, 413, 6113),
            ("express", 129, 700, 413, 6114),
            ("pickup", 131, 0, 412, 5411),
        ]:
            with self.subTest(delivery=delivery, coupon=coupon):
                expected = breakdown(6000, tax, total, bulk=600, loyalty=270,
                                     coupon=coupon, shipping=shipping)
                self.check_price([item(2000, 3)], expected, member=True,
                                 coupon=coupon, delivery=delivery)

    def test_tax_rounds_once_on_net_goods(self):
        for prices, tax, total in [
            ((103,), 8, 111),       # 8.4975
            ((100, 100), 17, 217),  # 16.5
            ((297,), 25, 322),      # 24.5025
        ]:
            with self.subTest(prices=prices):
                self.check_price([item(p) for p in prices], breakdown(sum(prices), tax, total))

    def test_large_integer_prices_keep_cent_precision(self):
        price = 1_000_000_000_000_000_200
        self.check_price([item(price)], breakdown(price, 82_500_000_000_000_017,
                                                  1_082_500_000_000_000_217))


if __name__ == "__main__":
    unittest.main()
