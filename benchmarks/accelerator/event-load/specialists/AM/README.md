# Billing open minutes by studio day

Every booking ends by the close of its 720-minute studio day. Discounts, refunds and guest charges stay inside their original bookings. Grouping by day therefore preserves every simultaneous charge without sorting the entire ledger.

When days outnumber postings, keep each first posting by reference. A second posting on the same day triggers list allocation. A lone booking contributes its length directly. For a contained adjustment, split the booking into adjusted and ordinary minutes. Disjoint pairs also need no sorting.

Other groups combine endpoint changes and credit each constant interval to its net rate. At 180 postings per day the solver switches from sorting distinct endpoints to scanning 721 boundary positions. Subtracting all nonzero durations from the report length recovers idle and cancelled minutes.

For n postings and k output rates, expected work is O(n + k log k) with linear storage. Cross-day bookings would require splitting first.
