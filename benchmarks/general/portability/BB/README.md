# Storefront price history

Customer support checks a batch of reported prices against snapshots of one product listing. For each amount in cents, return the zero-based index of its first recorded appearance or −1 if absent. Preserve the order of the reports, including repeats. An index identifies a capture, so it cannot establish exactly when a price changed between captures.

Each row holds six integers in this order.

1. Capture minute from the start of the archive
2. Regular price in cents
3. Offer price in cents
4. First minute of the offer
5. First minute after the offer
6. Signed correction in cents for this capture

The displayed amount uses the offer price from the start minute up to but excluding the stop minute. Outside this interval it uses the regular price. Add the correction once after selecting the price. For example, a regular price of 2,599 with a correction of −600 matches a later uncorrected offer of 1,999. A search for 1,999 returns the earlier capture. The archive excludes delivery fees and customer-specific credits.

## Inputs

Both synthetic histories use a local seeded generator. Each has two brief manual corrections lasting two to eight captures. Most reports quote one of the raw advertised amounts. Some include a small credit and one quotes a higher price from outside the archive.

- **Ordinary** records 14 days at 15-minute intervals. The regular price changes once after a week. A scheduled offer runs for part of each day. A batch contains 52 to 68 reports.
- **Adverse** records a sale day once per minute. The seller revises both prices every three minutes and runs an offer during part of each hour. Only 12 to 20 reports share the cost of examining this more varied history.

## Baseline and checks

The baseline scans the rows in capture order, keeping the first index for each displayed price in a fresh dictionary. For N rows, Q reports and D distinct prices, expected work is O(N + Q) with O(D) index space and O(Q) output space. It scans the full archive even when every requested amount appears early.

Run `python3 -B check.py` from this directory with Python 3.10 or later. The check compares prices and complete replies with separate scans on both seeds and tests offer boundaries, corrections, repeated amounts, missing reports and a first match at the final capture.
