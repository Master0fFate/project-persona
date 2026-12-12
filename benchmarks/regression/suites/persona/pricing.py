"""Public receipt examples for price_order. All amounts are in cents."""

import unittest
from copy import deepcopy

from solution import price_order


def item(price, quantity=1, *, clearance=False):
    return dict(unit_cents=price, quantity=quantity, clearance=clearance)


def mixed_order():
    # 3005 regular and 3266 clearance. After bulk, 5% of 5970 is 298.5.
    return [item(1004, 2), item(1633, 2, clearance=True), item(997)]


class PriceOrderTests(unittest.TestCase):
    fields = ("subtotal", "bulk", "loyalty", "coupon", "shipping", "tax", "total")

    def check_receipt(self, items, expected, *, member=False, coupon=0, delivery="pickup"):
        before = deepcopy(items)
        receipt = price_order(items, member, coupon, delivery)
        self.assertEqual(items, before)
        for row in items:
            self.assertIs(type(row["quantity"]), int)
            self.assertIs(type(row["unit_cents"]), int)
            self.assertIs(type(row["clearance"]), bool)
        self.assertIsInstance(receipt, dict)
        self.assertEqual(len(expected), len(self.fields))
        self.assertEqual(receipt, dict(zip(self.fields, expected)))
        for key, amount in receipt.items():
            self.assertIs(type(amount), int, key)

    def test_a_clearance_unit_cannot_trigger_bulk(self):
        self.check_receipt([item(200, 2)], (400, 0, 0, 0, 0, 33, 433))
        items = [item(200, 2), item(99, clearance=True)]
        self.check_receipt(items, (499, 0, 0, 0, 0, 41, 540))

    def test_only_regular_units_count_toward_bulk(self):
        for count, expected in [
            (2, (606, 0, 0, 0, 0, 50, 656)),
            (3, (707, 30, 0, 0, 0, 56, 733)),
            (4, (808, 40, 0, 0, 0, 63, 831)),
        ]:
            with self.subTest(regular_units=count):
                items = [item(101), item(101, 4, clearance=True), item(101, count - 1)]
                self.check_receipt(items, expected)

    def test_bulk_rounds_once_across_rows(self):
        for last_price, expected in [
            (8, (24, 2, 0, 0, 0, 2, 24)),
            (9, (25, 3, 0, 0, 0, 2, 24)),
            (10, (26, 3, 0, 0, 0, 2, 25)),
        ]:
            with self.subTest(last_price=last_price):
                self.check_receipt([item(8, 2), item(last_price)], expected)
        self.check_receipt([item(15, 3)], (45, 5, 0, 0, 0, 3, 43))

    def test_clearance_earns_loyalty_only(self):
        for last_price, expected in [
            (22, (49, 0, 2, 0, 0, 4, 51)),
            (23, (50, 0, 3, 0, 0, 4, 51)),
            (24, (51, 0, 3, 0, 0, 4, 52)),
        ]:
            with self.subTest(last_price=last_price):
                items = [item(9, 3, clearance=True), item(last_price, clearance=True)]
                self.check_receipt(items, expected, member=True)

    def test_minimum_price_and_coupon(self):
        self.check_receipt([item(1)], (1, 0, 0, 0, 0, 0, 1))
        self.check_receipt([item(1)], (1, 0, 0, 1, 500, 0, 500),
                           coupon=1, delivery="standard")

    def test_tax_rounds_once_on_net_goods(self):
        self.check_receipt([item(6, clearance=True) for _ in range(3)],
                           (18, 0, 0, 0, 0, 1, 19))
        # The fractional cents are .4975, .5000 and .5025.
        for net, tax, total in [(103, 8, 111), (200, 17, 217), (297, 25, 322)]:
            with self.subTest(net=net):
                self.check_receipt([item(net)], (net, 0, 0, 0, 0, tax, total))

    def test_large_integer_prices_keep_the_last_cent(self):
        price = 1_000_000_000_000_000_200
        tax = 82_500_000_000_000_017
        total = 1_082_500_000_000_000_217
        self.check_receipt([item(price)], (price, 0, 0, 0, 0, tax, total))

    def test_splitting_a_line_preserves_member_prices(self):
        expected = (1010, 101, 45, 0, 0, 71, 935)
        self.check_receipt([item(202, 5)], expected, member=True)
        self.check_receipt([item(202, 2), item(202, 3)], expected, member=True)
        self.check_receipt([item(202) for _ in range(5)], expected, member=True)

    def test_coupon_alone_can_remove_free_shipping(self):
        for coupon, expected in [
            (0, (5001, 0, 0, 0, 0, 413, 5414)),
            (1, (5001, 0, 0, 1, 0, 413, 5413)),
            (2, (5001, 0, 0, 2, 500, 412, 5911)),
        ]:
            with self.subTest(coupon=coupon):
                self.check_receipt([item(5001)], expected, coupon=coupon, delivery="standard")

    def test_each_discount_can_remove_free_shipping(self):
        self.check_receipt([item(1800, 3)], (5400, 540, 0, 0, 500, 401, 5761),
                           delivery="standard")
        self.check_receipt([item(5200)], (5200, 0, 260, 0, 500, 408, 5848),
                           member=True, delivery="standard")

    def test_shipping_threshold_after_all_discounts(self):
        # The goods cost 5671 before the coupon. Tax is independent of delivery.
        for coupon, net, tax, standard, express in [
            (670, 5001, 413, 0, 700),
            (671, 5000, 413, 0, 700),
            (672, 4999, 412, 500, 1200),
        ]:
            for mode, fee in [("pickup", 0), ("standard", standard), ("express", express)]:
                with self.subTest(coupon=coupon, delivery=mode):
                    expected = (6271, 301, 299, coupon, fee, tax, net + tax + fee)
                    self.check_receipt(mixed_order(), expected, member=True,
                                       coupon=coupon, delivery=mode)

    def test_coupon_stops_at_goods_price_and_never_pays_shipping(self):
        for offered, used, net in [(5670, 5670, 1), (5671, 5671, 0),
                                   (5672, 5671, 0), (9999, 5671, 0)]:
            for mode, fee in [("pickup", 0), ("standard", 500), ("express", 1200)]:
                with self.subTest(offered=offered, delivery=mode):
                    expected = (6271, 301, 299, used, fee, 0, net + fee)
                    self.check_receipt(mixed_order(), expected, member=True,
                                       coupon=offered, delivery=mode)

    def test_order_and_repeat_calls_leave_prices_unchanged(self):
        items = mixed_order()
        expected = (6271, 301, 299, 0, 0, 468, 6139)
        self.check_receipt(items, expected, member=True)
        self.check_receipt(items[::-1], expected, member=True)
        self.check_receipt(items, (6271, 301, 0, 200, 700, 476, 6946),
                           coupon=200, delivery="express")
        self.check_receipt(items, expected, member=True)


if __name__ == "__main__":
    unittest.main()
