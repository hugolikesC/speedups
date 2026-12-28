# Factory work order status board

A factory dashboard polls a complete work order export. Each row lists the order,
work centre, part, quantity and current status. The dashboard counts queued
orders (Q), running orders (R), holds (H), orders awaiting inspection (I),
completed orders (D) and cancellations (X).

`cases(seed)` generates 24 synthetic snapshots starting with 1,200 orders.
Each poll can bring zero to four changes. An order can change status, receive
a quantity correction or enter the queue as a new row. Completed and cancelled
orders stay in the export. The input consists solely of the full byte strings.

## Exact summary

`scan(data)` returns `(counts, first, last)`. The first count is the number
of line feeds. The remaining counts are status totals in Q, R, H, I, D, X order.
The last two fields retain up to two bytes from each end of the input.

For example, `b"WO351000|WC03|PIN-527|0025|Q\n"` produces
`((1, 1, 0, 0, 0, 0, 0), b"WO", b"Q\n")`. A status counts only when its
three-byte ending, such as `b"|Q\n"`, appears in full. An incomplete last
line contributes no count. Unknown endings contribute just the line feed.
This rule works on arbitrary bytes and does no validation of earlier columns.

`merge(a, b)` adds the counts and checks the join for a split ending. Every
crossing marker fits in the two bytes on either side. At most one can cross,
since no marker can overlap another. Keeping the new outer bytes therefore
gives the exact summary of the concatenation, in either grouping.

## Online implementation

Call `board = special()` once, then `board.apply(data)` for each snapshot.
An identical snapshot reuses the previous reply. For changed snapshots the
board compares 1,024-byte blocks by value, including up to two extra bytes
of lookahead. Each block owns markers and line feeds that start in it.
The extra bytes can complete a marker without duplicating counts. The board
subtracts stale totals and adds fresh counts for changed blocks.

The board retains the last snapshot and its blocks. It may inspect the full
input on every poll. An insertion near the beginning can shift almost every
block and require a full recount.

Run `python3 -B check.py` with Python 3.10 or newer. It checks both generated
streams against an independent line parser, including retained replies,
interleaved instances, binary inputs, truncations and unaligned splits.
It also tests every pair of zero to two boundary bytes using all eight
marker symbols and one byte representing all remaining values.
