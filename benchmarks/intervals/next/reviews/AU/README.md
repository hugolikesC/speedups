# Auditing ordered label layout and repeated print runs

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with Python 3.10 or later. The check loads those two trusted modules and
compares each evaluator separately with an independent answer. A mismatch
raises an exception and gives a nonzero exit status.

The ordinary job lays out labels on a sheet 23 columns wide. A label that
does not fit starts a new row. Each result records the final occupied
width, label count, row advances, unused space at wraps, sums of row and
column coordinates, and absolute source indices of the first and last
wraps. Joining two pieces shifts the row coordinates of every label in
the second piece by the first piece's row advances. This makes order
observable. The oracle places labels individually for ordinary ranges.

For repeated copies, the oracle fills the first partial row, counts whole
rows by division and adds the final partial row. Arithmetic series give
the coordinate sums even at the maximum legal count. Each copy retains
the same absolute source index.

The adversarial run starts a seven-state cycle at occupied width 12.
Another starting width joins that cycle before reaching the saved origin.
Queries end before, at and beyond the origin and cross the 256-turn
boundary. A further 513 distinct counts exercise cache eviction.
Replacements change the cycle and put equal widths at different offsets.

A separate packing list records every visible label in source order.
Overlapping queries cross a shared cut in a 13-block array with a short
last block. Edits touch both neighbors of the cut and the last block.
A dense batch and duplicate writes exercise invalidation before subsequent
whole-array queries. Opaque items and contributions reject comparison,
hashing and truth testing.

The script checks 1,041 operations per evaluator, including 997 replies
that it checks again after releasing the engines. These traces cover
selected finite layouts. They do not exhaust arbitrary transition graphs.
A request ending before a known cycle origin can still require folding
every visited edge. Storing complete prefixes and suffixes can also
consume quadratic space in the cycle length if each contribution grows
linearly with the number of visits.
