# Store checkout

Write regression tests for `evaluate(case)` in `subject.py`. Check the returned estimate against the approved rules below.

## Input

The input is one flat JSON object. Supply all fields. Every combination is valid. Use integer cents for money and whole points for rewards.

| Field | Meaning | Allowed values |
| --- | --- | --- |
| `tier` | Membership at checkout | `guest`, `core`, `plus`, `premier` |
| `channel` | Order source | `counter`, `web`, `app` |
| `regular_cents` | Regular-price goods | 0 to 50000 |
| `sale_cents` | Sale goods | 0 to 50000 |
| `excluded_cents` | Goods outside the rewards program | 0 to 50000 |
| `shipping_cents` | Delivery charge for any order source | 0 to 5000 |
| `offer` | Coupon submitted | `none`, `save10`, `app8`, `club15` |
| `voucher_kind` | Voucher submitted | `gift`, `promo`, `service` |
| `voucher_cents` | Unused voucher value | 0 to 50000 |
| `days_left` | Days to expiry, with zero for today | −30 to 365 |
| `point_balance` | Points on the account before checkout | 0 to 100000 |
| `points_requested` | Points the shopper wants to spend | 0 to 100000 |
| `bonus_day` | Store bonus event | `true`, `false` |
| `birthday` | Shopper qualifies for a birthday award | `true`, `false` |

All ranges include both limits. All tiers except `guest` are members. Use the remaining balances at each step. An offer or benefit gives zero if its conditions fail.

## Checkout order

1. **Coupon.** Reduce regular-price goods only. Round percentage discounts to the nearest cent, with half cents rounded up.
   - `save10` gives any shopper 10% off regular goods if the regular subtotal is at least 3000. The maximum discount is 1800.
   - `app8` gives members who order in the app up to 800 off regular goods. Regular and sale goods together must total at least 5000. The discount cannot exceed the regular subtotal.
   - `club15` gives plus and premier members 15% off regular goods. The maximum discount is 2500.
   - `none` gives no discount.
2. **Promotional voucher.** A `promo` voucher works for members through the expiry date if the coupon discount was zero. Regular and sale goods together must total at least 4000. Apply as much of the voucher as possible to regular goods only.
3. **Delivery credit.** Add the remaining regular and sale amounts to get the eligible subtotal. A zero subtotal gives no credit. Premier members receive full delivery credit. Plus members receive up to 995 if the subtotal is at least 5000. Core members receive up to 795 for app or web orders with a subtotal of at least 7500. Credit cannot exceed the delivery charge.
4. **Point redemption.** Guests cannot spend points. Members may spend up to the smaller of their balance and request. Each complete block of 100 points pays 50 cents. Points can cover up to 75% of the eligible subtotal for premier members and 50% for other members. Use the largest number of complete blocks within both limits. If fewer than two blocks fit, spend zero points. Apply the credit to regular goods first, then to sale goods.
5. **Payment.** Add the remaining regular and sale amounts, excluded goods and remaining delivery charge. A `gift` voucher never expires and may pay the entire bill. A `service` voucher works through the expiry date and may pay everything except excluded goods. Use as much as possible up to the voucher value. A promotional voucher has already been processed.
6. **Points earned.** Guests earn zero. For members, use the regular and sale amounts after point redemption and before payment vouchers. Add all applicable awards.
   - Each full 100 cents of regular goods earns 1 point for core, 2 for plus and 3 for premier.
   - Each full 200 cents of sale goods earns 1 point for all members. Discard each subtotal's remainder separately.
   - On a bonus day, add 1 point per full 100 cents of regular goods.
   - For app orders with at least 3000 in regular goods, add 50 points.
   - If `birthday` is true and regular and sale goods together total at least 2500, add 250 points for premier members or 150 for other members.

## Output

Return one JSON object with seven integer fields.

| Field | Value |
| --- | --- |
| `coupon_cents` | Coupon discount applied |
| `voucher_used_cents` | Value used from the submitted voucher |
| `shipping_credit_cents` | Delivery credit applied |
| `points_spent` | Points taken from the account |
| `points_credit_cents` | Value paid with points |
| `amount_due_cents` | Unpaid bill after all credits and payments |
| `points_earned` | New points from this order |
