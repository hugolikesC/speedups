# Warehouse reorder quantities in full cases

Each catalog row asks how many units to buy for one product. Stock on
hand includes allocated units. Scheduled receipts arrive before the next
stock review. The buyer needs enough free units to reach a target and
must order whole cases. No purchase is needed if the target is met.

A record is printable ASCII bytes. It contains a product code without
commas, four unsigned four-digit counts and a two-digit case size from
01 through 99. Commas separate the fields. The counts are on hand,
allocated, incoming and target, in that order. The format permits
backorders. For example, `A,0120,0050,0024,0100,12` leaves 94 units free.
The shortage is six, so the order is one case of 12 units.

## One numeric conversion per row

`convert` splits the fields and computes the shortfall directly. The batch
implementation uses the exact widths and column order to combine parsing
and subtraction. It replaces the four commas in the last 22 bytes with
zeros and reads one decimal integer. Write B = 100000 and call the four
counts s, a, i and t. With case size p this integer is

    1000 * (s * B**3 + a * B**2 + i * B + t) + p

Modulo B + 1, B acts like minus one. Taking the remainder of the whole
integer modulo 1000 times (B + 1) therefore preserves the case size in
the low three digits. The higher digits give the remainder of the
shortfall t + a - s - i modulo 100001.

Each count is at most 9999. A nonnegative shortfall is at most 19998, so
the combined remainder stays below 20000000. A negative shortfall wraps
to at least 80003 in the high digits and needs no order. For the lower
range, division by 1000 recovers the exact shortfall and case size.
Adding the remainder of the negated shortfall modulo the case size
rounds up to the smallest sufficient multiple.

## Scope and checks

A uniform batch needs one calculation. For larger batches a small sample
from the beginning, middle and end can trigger a temporary dictionary
of distinct rows. Reuse requires full row equality, including counts.
Gathering the results in the original order preserves every occurrence.
No state survives the call. A misleading sample can add unnecessary
hashing or miss repeats. Slicing and decimal conversion also cost work
on short batches. Different widths or column order require a new parser
and a new bound.

`unique(seed, n)` assigns product numbers in disjoint blocks of 10000
with at most 8192 rows per catalog. Run `python3 -B -bb check.py` with
Python 3.10 or newer. The checks cover both full catalogs, mixed and
repeated rows, reversed order and the extreme shortfalls. They also
verify that each answer is a case multiple and one fewer case would
fall below the required nonnegative quantity.
