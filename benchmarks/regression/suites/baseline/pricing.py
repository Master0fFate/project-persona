"""Contract tests for price_order. All example amounts are in cents."""

import unittest
from copy import deepcopy

from solution import price_order


def item(price, quantity=1, *, clearance=False):
    return {"unit_cents": price, "quantity": quantity, "clearance": clearance}


class PriceOrderTests(unittest.TestCase):
    def check_order(self, items, *, member=False, coupon_cents=0, delivery="pickup",
                    subtotal, bulk=0, loyalty=0, coupon=0, shipping=0, tax, total):
        original = deepcopy(items)
        result = price_order(items, member, coupon_cents, delivery)
        self.assertEqual(items, original)
        self.assertIsInstance(result, dict)
        self.assertEqual(result, {
            "subtotal": subtotal, "bulk": bulk, "loyalty": loyalty, "coupon": coupon,
            "shipping": shipping, "tax": tax, "total": total,
        })
        for key, amount in result.items():
            self.assertIs(type(amount), int, key)

    def test_clearance_units_do_not_qualify_two_regular_units_for_bulk(self):
        self.check_order([item(101, 2), item(50, 3, clearance=True)],
                         subtotal=352, tax=29, total=381)

    def test_clearance_only_order_earns_loyalty(self):
        self.check_order([item(10, 3, clearance=True)], member=True,
                         subtotal=30, loyalty=2, tax=2, total=30)

    def test_discounts_across_lines_and_half_cent_rounding(self):
        # Regular goods cost 315. Bulk rounds from 31.5, loyalty from 20.5.
        # The coupon leaves 200 in taxable goods, with 16.5 in tax.
        items = [item(111), item(127, clearance=True), item(102, 2)]
        self.check_order(items, member=True, coupon_cents=189, delivery="standard",
                         subtotal=442, bulk=32, loyalty=21, coupon=189,
                         shipping=500, tax=17, total=717)

    def test_bulk_rounding_on_both_sides_of_half_a_cent(self):
        self.check_order([item(104, 2), item(106)],
                         subtotal=314, bulk=31, tax=23, total=306)
        self.check_order([item(101), item(102), item(113)],
                         subtotal=316, bulk=32, tax=23, total=307)

    def test_bulk_applies_to_every_unit_above_three(self):
        self.check_order([item(1001, 4)], subtotal=4004, bulk=400, tax=297, total=3901)

    def test_loyalty_rounds_once_for_the_whole_order(self):
        self.check_order([item(110), item(99)], member=True,
                         subtotal=209, loyalty=10, tax=16, total=215)
        self.check_order([item(106), item(105)], member=True,
                         subtotal=211, loyalty=11, tax=17, total=217)

    def test_tax_rounds_once_for_the_whole_order(self):
        self.check_order([item(6), item(6)], subtotal=12, tax=1, total=13)
        self.check_order([item(103)], subtotal=103, tax=8, total=111)
        self.check_order([item(297)], subtotal=297, tax=25, total=322)

    def test_each_discount_can_remove_free_shipping(self):
        self.check_order([item(1800, 3)], delivery="standard",
                         subtotal=5400, bulk=540, shipping=500, tax=401, total=5761)
        self.check_order([item(5200)], member=True, delivery="standard",
                         subtotal=5200, loyalty=260, shipping=500, tax=408, total=5848)

    def test_shipping_threshold_after_all_discounts(self):
        # Goods cost 5130 before the coupon. Check net values 4999, 5000 and 5001.
        cases = [
            ("standard", 131, 500, 412, 5911),
            ("standard", 130, 0, 413, 5413),
            ("standard", 129, 0, 413, 5414),
            ("express", 131, 1200, 412, 6611),
            ("express", 130, 700, 413, 6113),
            ("express", 129, 700, 413, 6114),
        ]
        for delivery, value, shipping, tax, total in cases:
            with self.subTest(delivery=delivery, coupon_cents=value):
                self.check_order([item(2000, 3)], member=True, coupon_cents=value,
                                 delivery=delivery, subtotal=6000, bulk=600, loyalty=270,
                                 coupon=value, shipping=shipping, tax=tax, total=total)

    def test_nonmember_coupon_can_cover_clearance_goods(self):
        items = [item(1530, 4), item(75, 8, clearance=True)]
        self.check_order(items, coupon_cents=6107, delivery="express",
                         subtotal=6720, bulk=612, coupon=6107,
                         shipping=1200, tax=0, total=1201)

    def test_coupon_alone_can_remove_free_shipping(self):
        self.check_order([item(5000)], coupon_cents=1, delivery="standard",
                         subtotal=5000, coupon=1, shipping=500, tax=412, total=5911)

    def test_coupon_cannot_pay_for_shipping(self):
        for delivery, fee in [("pickup", 0), ("standard", 500), ("express", 1200)]:
            for value in (5130, 7000):
                with self.subTest(delivery=delivery, coupon_cents=value):
                    self.check_order([item(2000, 3)], member=True, coupon_cents=value,
                                     delivery=delivery, subtotal=6000, bulk=600, loyalty=270,
                                     coupon=5130, shipping=fee, tax=0, total=fee)

    def test_large_prices_retain_cent_precision(self):
        self.check_order([item(1_000_000_000_000_000_005, 3)], member=True,
                         subtotal=3_000_000_000_000_000_015, bulk=300_000_000_000_000_002,
                         loyalty=135_000_000_000_000_001, tax=211_612_500_000_000_001,
                         total=2_776_612_500_000_000_013)


if __name__ == "__main__":
    unittest.main()
