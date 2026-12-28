# Shared copier credits with monthly carryover

A workspace pools print credits for each group using its copiers. A usage
report needs the remaining allowance for each group at the end of its log.
It does not track which print jobs exceeded the allowance.

Each independent log starts with an integer balance from 0 through 160.
A byte records one page or one change of period. The transition table
gives the next balance for every event and starting balance.

| Event | Meaning | Effect |
|---|---|---|
| 0 | Monochrome page | Deduct one credit, stopping at zero |
| 1 | Color page | Deduct four credits, stopping at zero |
| 2 | New month within a year | Grant 120 credits and carry over up to 40 unused credits |
| 3 | Start of a year | Set the balance to 120 with no carryover |

An annual renewal replaces the usual monthly grant. For example, starting
with 26 credits, a color page and a monochrome page leave 21. The next
monthly grant raises the balance to 141. Two more color pages leave 133.

## Generated logs

Each seed produces 64 groups. Each log starts just after a grant and
covers 8 to 14 full months plus a partial month. Groups differ in monthly
volume and the share of color jobs. Each month adds up to 24 pages of
variation to a usual volume of 64 to 114 pages. Jobs produce runs of
one to six pages of the same kind. The starting month determines where
annual renewals fall.

## Handwritten method

The specialist finds the last annual renewal and ignores earlier activity.
Within a period, deductions combine into one charge equal to the number
of pages plus three times the number of color pages. Byte searches and
counts use the original log without copying slices.

Work backwards one period at a time. Represent the portion already
processed by adding a shift to the incoming balance and then clipping
the result to a lower and upper limit. Initially the shift is zero
and the limits are 0 and 160.

Prepending a monthly grant and its following pages adds 120 minus that
period's charge to the shift. Only 0 to 40 credits can carry in. The
possible shifted balances therefore range from the updated shift to
that shift plus 40. Clip both endpoints to the old limits. If the
endpoints agree, the final balance is fixed. Otherwise they become
the new limits. This works even on exhaustion because the shift never
exceeds the lower limit, so any negative balance has the same effect
as zero. Finally, deduct the earliest period's pages from the supplied
or renewed balance and apply the accumulated shift and limits.

The method uses constant working space per history and scans at most
a linear number of bytes. It assumes the stated credit rules. Frequent
period changes can require many searches, and the method cannot recover
intermediate balances from a final answer.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks
compare ordered results against chronological replay on both seeds,
all single transitions, short event combinations and carryover boundaries.
