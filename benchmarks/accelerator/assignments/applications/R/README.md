# Daily stock and cumulative demand

A shop receives cartons of twelve units on a repeating two-day schedule. Each morning it adds the delivery and deducts all units requested that day. A negative balance counts outstanding orders. Requested units accumulate even when stock runs out.

The report adds each closing balance to a signed total in unit-days. Dividing that total by the reporting period would give the mean closing balance. Only after recording both totals does the shop increase daily demand by a fixed number of units and exchange the two delivery quantities.

Alternating receipts grow linearly in total. Cumulative demand and closing stock grow at most quadratically, so the sum of closing balances grows at most cubically. Every coefficient after t days has magnitude at most 12(t + 1)³. That bound needs at most 154 bits through 10¹⁵ days. Long projections test arithmetic. They assume no lost orders or changes in purchasing policy.

Run `python3 -IBS -bb check.py` for verification.
