# Data quality

- **Duplicate order rows:** 3,702 affected. Keep one row per order_id.
- **Test orders:** 900 affected. Excluded (is_test).
- **City spelling variants:** 102,359 affected. Mapped to four names.
- **UTC timestamps:** 102,224 affected. Converted to IST (+5:30).
- **Refund rows:** 10,005 affected. Attached to the original order after removing 123 duplicates.
- **Cancelled orders:** 8,661 affected. Excluded.
- **Missing delivered_minutes:** 18,921 affected. Refunded and cancelled raw rows; not imputed.
- **Missing promo_code:** 280,899 affected. Treated as no promo.

Delivered orders after cleaning: 316,981. 9,939 of 10,005 refunds are partial and no order has more than one.
