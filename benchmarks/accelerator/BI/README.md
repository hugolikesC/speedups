# Store replenishment by full cases

A retailer previews how many six-unit beverage cases each store can receive. A line can use the regional depot, a local staging area, either one or neither. A shipment must come from one source. These are independent options against a snapshot. Accepting one would require a later reservation step.

## Input and output

Each frame contains a complete list of packed inventory lines. There are no separate settings or edits. The six unsigned bytes of each integer, starting at the low end, hold the shelf target, units on hand, depot stock, depot commitments, local stock and local commitments. Bits 48 and 49 enable the depot and local routes respectively. Counts are in individual units.

The score is the positive shelf shortage capped at the largest available quantity from an enabled source. Negative balances contribute zero. The second stage divides by six and rounds down. Each frame returns one case count per line in input order, preserving duplicates.

For example, a target of 31 with 12 on hand leaves space for 19 units. A depot holding 23 with 12 committed can supply 11 units. A local bin holding 29 with 10 committed can supply 19. Closing the local route changes the recommendation from three cases to one. With both routes closed it is zero.

## Workloads

* Ordinary dispatch revisits twelve stores with sixteen varieties each over 28 snapshots. Sales, receipts and reservation changes affect some lines. One store changes a route flag between frames, redirecting the calculation for all sixteen varieties there.
* Promotion dispatch visits a new region in each of 28 waves. Eight to fifteen stores share a depot, with a local staging area for up to three stores. Shelves are depleted and existing commitments leave at most 36 units available per bin. Exact inventory lines seldom repeat.

## Specialist and transfer

Let P map a signed unit balance to the number of whole cases after clipping at zero. P is nondecreasing, so it preserves both the minimum and maximum of two quantities. The specialist can therefore convert each balance to cases first, take the larger enabled supply and cap it at the shelf limit. If the depot already covers that many cases, local stock cannot change the answer. Even a depot with 18 units covers the same three cases as a 19-unit shortage.

All three balances use the same operation on two bytes. There are just 511 possible differences. The specialist converts those differences once per call and builds a 65,536-byte lookup table from overlapping slices. For byte values x and y, table entry x + 256y holds P(x − y). The subtraction must precede rounding. Six units with one committed cannot supply a whole case.

A runtime with proven monotonicity could move the final conversion through minima and maxima when no intermediate unit result is observable. It could then share one small table across all occurrences of the same bounded calculation. Opaque callbacks alone do not establish these laws.

A second, independent shortcut caches the final answer by complete input line within the call. After two frames with fewer than one hit per eight lookups it bypasses this cache for one frame. Continued misses double the pause up to eight frames. A productive probe clears the backoff. This policy needs only pure functions and observed reuse. It can miss a sudden return to repeated lines. The table also costs setup and temporary space even on short jobs.

Run `python3 -B check.py` for seeds 1 and 2, a hand-checked routing example and combinations around case boundaries. The checks compare the full results with fresh evaluation of both stages and an independent byte decoder.
