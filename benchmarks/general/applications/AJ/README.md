# Shelf replenishment polls

A store display shows how many shelf locations need restocking and how
many units to bring out. Each location has two unsigned bytes in order,
the quantity on the shelf and its target. Both range from 0 through 255.
A location contributes the positive part of target minus quantity.
Surplus at one location cannot cover another. A trailing quantity without
a target stays pending.

Each job contains 48 complete snapshots of 8,000 locations, one every
five seconds. The inventory feed publishes every 20 seconds. Each update
removes up to three units at each of one to five sampled locations, with
stock bounded below by zero. With probability one third a worker also
refills 12 neighboring locations to their targets. The seed varies the
starting stock, targets, sales and refills. Polls include no change flags
or location indices.

## Exact summary

The seven integer fields are length modulo two, first byte, last byte,
short location count, units needed, then the same two totals for pairs
starting at odd offsets. The display uses pairs starting at even offsets.
Both endpoints are −1 for empty input and all other fields are zero.

For example, bytes 3, 8, 9, 6, 0 give (1, 3, 0, 1, 5, 1, 1). The first
location needs five units. The last zero is pending. Appending a target
of four makes two locations short by nine units altogether.

Joining pieces adds one crossing pair, from the last byte of the left
piece to the first byte of the right. Its start is at offset −1 relative
to the right piece. Add it to that piece's odd totals, then swap the two
phases if the left length is odd. Every adjacent pair is counted exactly
once in its correct phase regardless of grouping. Empty input is neutral.

The scanner uses 16-bit lanes in Python integers. Adding 256 before each
subtraction keeps the result between 1 and 511, preventing borrows between
lanes. The ninth bit selects the nonnegative differences. A missing target
is treated as zero for this calculation, so it adds no shortage.

## Online implementation

The specialist compares the complete bytes with the previous poll. On a
change of equal length it compares 1,024-byte pages, each including one
extra byte if available. This overlap lets each page own all pairs starting
inside it. Page starts are even, so the two totals can be summed by phase.
A length change rebuilds all pages. The instance retains only the previous
snapshot, its page summaries and its answer. Equality checks can still
read the entire input. Scattered changes can require a full recount.

Run `python3 -B check.py` with Python 3.10 or later. The independent checks
cover both seeds, all byte pairs, unaligned splits, empty inputs, page
edges, size changes, interleaved instances and retained answers.
