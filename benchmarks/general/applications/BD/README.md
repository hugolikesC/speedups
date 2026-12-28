# Tote planning for active grocery deliveries

A delivery hub polls its open orders before staging a dispatch. Every item
takes one tote slot. A tote holds 12 items and cannot serve two orders.
Three popular products have dedicated pick stations. The hub needs the
tote count and the number of orders visiting each combination of stations.

## Snapshot and answer

Each nonzero byte identifies one item by product code. Zero separates
orders. Empty orders are ignored. A nonempty fragment at either end counts
as an order, even without a terminator. Duplicate orders count separately.
Codes 1, 2 and 3 set station mask bits worth 1, 2 and 4 respectively.
Repeating a product takes more space but adds no station visit.

`scan(data)` returns a tuple containing the following fields in order.

1. A Boolean indicating whether a separator occurs.
2. The leading fragment's item count and station mask as a pair.
3. The trailing fragment's item count and station mask as a pair.
4. The total number of items.
5. The total number of totes, rounding up separately for each order.
6. Eight order counts indexed by station mask. Bin zero counts orders
   visiting none of the three dedicated stations.

Without a separator both edge pairs describe the same fragment. An empty
fragment has pair (0, 0).

## Combining fragments

Only the last fragment on the left and the first on the right can join.
If both are nonempty, `merge` removes their two provisional contributions
and adds one order with the combined length and bitwise union of masks.
If a side has no separator, its outer edge also extends across the join.

For example, joining item codes 1, 1 with 2, 0, 4 gives two orders. The
first uses stations 1 and 2. The second visits no dedicated station.
The result needs two totes in place of the three estimated by counting
the pieces separately. The correction reconstructs the exact scan of the
concatenation. Merging is therefore associative as long as the pieces
stay in sequence.

## Traffic and manual implementation

Each job contains 34 complete snapshots, beginning with an empty queue
and a loaded shift of 600 to 680 orders. The next 32 polls include arrivals,
basket revisions, cancellations, two unchanged polls and four waves of
oldest orders leaving for delivery. New baskets have 6 to 14 product
selections, occasionally with two units. The popular products account for
10%, 7% and 5% of selections. The rest are uniform across codes 4 to 255.

`special()` creates an independent monitor. Its `apply(data)` checks for an
identical snapshot, then splits changed snapshots into orders. A local
dictionary reuses station masks and tote counts by exact order bytes.
It clears when stored key bytes or entry count exceed twice the respective
current snapshot size or fragment count. New keys can add at most one
snapshot's worth of storage. Splitting, hashing and examining all orders
still require linear work on changed snapshots under usual dictionary
costs. Cheap fresh scans can be preferable for rapidly changing baskets.
A merge uses fixed space and a fixed number of counters.

Run `python3 -B check.py` here on Python 3.10 or later to compare the
results with an item-by-item reference, including arbitrary binary splits,
empty snapshots, repeated orders and retained answers.
