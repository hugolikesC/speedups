# Sharing calculations across rows of an editable view

`improved(payload)` returns the initial frame and a complete immutable
frame for every batch of writes. It requires the stated cell layouts,
valid integer edits and a fixed number of rows. All state belongs to one
call. Each batch is handled before the next one is read.

The common step is to express a collection of rows in terms of a smaller
set of shared values. An edit can change which shared value a row uses,
the value itself, or both. Keep the underlying edit even if the displayed
answer does not change. Only a completed frame is exposed to the caller.

The original subscriber masks discover readers of changed cells. The
specialist in *When the edit already identifies the affected rows* uses
band subtotals, pixel positions and inverse links. This implementation
uses those structural rules too. Its main additions are packed arithmetic
for a shared parameter, moving existing immutable answers between rows,
and omitting work for invisible edits. These are specializations using
known techniques from incremental view maintenance and integer packing.
They require knowledge of each formula.

## A column per changing rate

For orders, group nonzero subtotals by band. Collapse repeated writes to
their final values. Detach each edited line once and price it from its
final quantity, price, band and rate after repricing the remaining group
members. This avoids intermediate prices when several columns change.
A row edit invalidates the packed representation.

When repeated rate edits each touch at least half the rows, accumulate
their fanout. After two row counts of this work, try packing if there
are at most 24 active bands and at least four rows per active band on
average. These are cost heuristics. Each band gets a long integer with
its subtotals in their original row positions and zeros elsewhere.
Each row occupies one fixed-width field. Multiplying a column by a
single integer applies the same weight to all its rows. Adding the
columns puts every answer back in display order without a scatter loop.

Let g be a nonnegative subtotal below 2³², f the retained fraction in
basis points from 0 through 10000, and Q a byte-aligned power of two
strictly greater than 10000 times the largest subtotal. Set the weight
to the ceiling of fQ divided by 10000. Then

    0 <= g * weight / Q - g * f / 10000 < 1 / 10000

Adding one half to the exact product places it on the grid of multiples
of 1/10000. The upward error is strictly smaller than a grid step.
Taking the floor therefore yields exactly the required rounded amount,
including ties. Each field reserves the low bits for Q and 32 more bits
for the answer. At most one column contributes to a row. Its product
plus Q/2 is below Q times 2³², so no carry crosses a field boundary.
A little-endian unpack skips the low bytes and returns plain integers.
Wider or negative subtotals and out-of-range factors use scalar integer
arithmetic. A later sparse edit can resume from the last output tuple.

The dense check has 64 lines in four bands and nine changes of all four
rates. The band dictionary rival prices 640 rows including initialization.
Here the first two frames use 128 scalar row prices. The remaining eight
use 32 column multiplications in total, plus weight calculation, addition
and unpacking. Building the columns and the unpacking layout costs work.
With B bands, the packed columns occupy O(Bn) bytes under these bounds.
Each long multiplication by a bounded weight still processes up to O(n)
bytes. This reduces Python loop iterations without eliminating linear
data movement. Alternating two broad batches with one line edit can
discard the columns after a single use.

The same calculation applies to a shipping tariff table. Distances stay
fixed while a few zone multipliers change. The denominator, rounding
grid and maximum output determine the safe field width.

## Share a route by its first destination

For links L, the row for stop i is the triple for destination L[i].
The triple for destination v is (v, L[v], L[L[v]]). After final writes,
only a changed v or one whose new successor changed can have a different
triple. For every other v, both links are unchanged. Rebuild the triples
for these destinations if used, and for destinations gaining their first
reader. Refresh their readers and repoint edited rows. A hub with many
incoming links now needs one shared tuple for all of them. Updating their
references still takes work proportional to their number.

A verified target swap in a permutation just exchanges two row references
before repairing the triples. With changed stops u and v, the only
candidate destinations are u, v and their two new predecessors. Four
tuple constructions suffice, compared with six in the rival's swap
loop. Coincident destinations on short cycles give the same triple on
each assignment. A general edit builds predecessor sets and stays on
the general path, which can cost more on small graphs.

## Invisible layer edits

A transparent pixel reads only its background and an opaque one only
its foreground. A write to the hidden source updates its plane and skips
blending. Later opacity edits see the stored value. Interior opacity
uses the specialist's integer blend with the background factored out.
If no pixel value changes, the previous frame tuple is reused. A batch
that changes a pixel and restores it may still copy a frame. Mostly
visible edits can pay extra checks without saving any copies.

## Checks

Run `check.py` with the original and specialist Python modules as its two
arguments, in that order. It compares direct evaluation, read sets,
subscriber masks, the specialist and this implementation on both supplied
seeds and additional cases. These cover all starting permutations through
four stops, all three-stop link tables, a hub, hidden writes, every opacity,
five packing widths, large integers, mixed updates and repeated rebuilds.
The checks compare entire frames and types and revisit saved results.
The work counts above give no elapsed-time comparison.
