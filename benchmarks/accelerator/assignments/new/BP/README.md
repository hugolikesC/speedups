# Three-month advance ledger

A synthetic equipment fund issues advances at each month end. Each group repays principal in three equal monthly instalments starting the following month. The first three fields give instalments in dollars for groups with one, two and three payments remaining. The next group borrows three times `next_part`. Its successors increase this instalment each month by `step_up` dollars.

Each tick adds one cent per opening dollar of `balance` to `fee_cents` and records principal collections in `repaid` dollars. The groups then age together. The closing balance weights each instalment by its remaining payment count. Fees never compound. The model excludes defaults and prepayments.

After t ticks, each instalment is bounded by (t + 1) times the largest initial magnitude M. Every field is bounded by (1 + 6t(t + 1))M. This covers cumulative totals and, on unit inputs, every transformation column. Both fit within 128 bits through 10¹⁵ ticks.
