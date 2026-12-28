# Index only the dependencies that a batch can change

A batch of table replacements reveals which records can change. Use that
set to prune the reverse index, group readers that always move together
and keep exact intermediate values where rounding would hide an edit.
Apply every write in order. Return an initial tuple and one complete tuple
after each write, including duplicates and unchanged writes.

For example, consider a spreadsheet with fixed tax formulas and a list of
proposed amendments. Every output still needs an initial value. Only cells
whose prices or tax rules could change need subscriptions. A price record
that might switch tax rules must keep all of its line references, even when
the initial rule is fixed.

## What carries over

The original reverse reader masks work for opaque evaluations by observing
their reads. The competing incremental method uses per-line discount deltas,
memoized snapshots, suffix replay and weighted grid incidences. This version
uses those ideas with knowledge of how the three operations read the table.
The batch filter works more generally when a program can identify every
address that could be replaced. The packed arithmetic below is specific to
integer percentage deductions.

With T table records, Q views, E edits and U distinct written slots, the
method copies T references and materializes the edits if needed. Building
the write set takes E visits and O(U) expected dictionary space. An
unchanged write may enlarge the set harmlessly. The small keypad uses
direct byte addresses and skips the set. Fresh snapshots still require
Q output positions, and the history holds E + 1 references. All indexes,
compiled constants that depend on inputs and cached replies last one call.

The filter is safe because a record outside the set cannot change during
the job. A dependency through an address computed from other records may
still move. Retain the editable selector and repair its dependent reads
whenever the selector changes. This requires a complete batch of valid
replacements, fixed ordered views and immutable integer records. A live
stream with unknown future writes would need a larger conservative set or
an index rebuild. Merely filtering the initial reads would be unsound.

## Products and promotions

Price each line once. Keep its basket index and quantity if either its
product or current promotion can change. Group retained lines by product,
and attach each group once to its current writable promotion. A promotion
change adjusts each qualifying line using its own rounding rule. A product
change moves at most one group between promotions and adjusts every line in
the group. When a record plays both roles, first change the promotion at
the old prices, then change the product under the updated rules. These two
differences telescope to the exact new amount even for a self-reference.

In the promotion switch check, one product appears on nine lines. Moving
it from writable rule 1 to writable rule 2 takes one group removal and one
insertion. The competing per-line index removes and inserts nine entries
each. Both methods still visit all nine lines to update the totals. A
promotion affecting many different products incurs extra group lookups.

During consecutive changes to a promotion with no product uses, an earlier
value restores the complete previous table. Keep its immutable reply until
another slot actually changes. For an unseen rate after the first change,
try packing if the threshold stays fixed. Restore the old discounts to
form the base. Put each basket in a 64-bit lane, with a separate column
for each eligible line position. For example, two lines of one cent at
50 percent each earn zero discount. Summing before rounding would wrongly
deduct a cent. A column per line preserves both floors.

For a gross amount g and percent p, let z = g times p. Packing requires
0 through 100 for p and 0 <= 100g < 2^30. Multiplying z by 42949673 and
shifting right 32 bits gives exactly floor(z / 100). Multiplication by
100 gives 2^32 + 4 for this constant, so the extra fraction is
4z / (100 times 2^32), strictly below 0.01. The largest possible
fractional part of z / 100 is 0.99. No product reaches 2^64. Masking the
low 32 bits of each shifted lane removes bits from its neighbor. Each
base fits unsigned 64 bits and covers the sum of its eligible amounts,
so subtraction cannot borrow across lanes.

The compiler also declines rules covering fewer than Q/2 lines, empty
eligible sets and layouts whose padded columns exceed four times the
eligible line count. Failed guards use ordinary integer deltas. For F lines
under a rule and D columns the packed path takes O(F + QD) setup and
D operations on integers up to 64Q bits per fresh rate,
each comprising a multiplication, shift, mask and subtraction. Converting
the result back to Q Python integers remains necessary. A short run or a
frequently changing threshold can waste the setup.

The balanced check has 96 baskets, three eligible lines each and 20 distinct
new rates. Both methods initially price 288 lines. The competitor restores
288 discounts and applies 5,760 individual discounts. Here the first edit
visits 288 lines for old and new amounts. Compilation visits 288 lines
again to restore the base, checks row sums and packs three columns. The
remaining 19 edits use 57 packed column updates and 19 tuple conversions.
These wide operations still process data proportional to the lane count.

## Keypad paths

Store actual read addresses in order, with cumulative view ends. Search
the address bytes for the changed slot. For tables wider than one byte,
give writable slots nonzero byte tags and keep the full addresses for
verification. Collisions only add comparisons. Binary search on the ends
locates each affected view, including when empty views share an endpoint.

Before a match, all reads still agree. Start at the replacement state and
rewrite subsequent addresses until the next address agrees with the old
one. At a fixed key, equal addresses imply equal incoming states. Resume
the search at that position, since the same edited slot might recur.
Update the path even when the final state stays unchanged.

In the 128-key common suffix check both routes rejoin at the third key.
After the first changed transition, each edit needs one further table
lookup versus 127 for suffix replay. This still requires an address
comparison and a byte search through the remaining trace. With L total
keys, setup and trace storage are O(L + Q), plus the wide tag dictionary
when needed. Each actual edit can scan L bytes, with O(log Q) work per
affected view to locate its endpoint. Long traces with rare hits favor
an inverted index. In the adversarial check all 16 paths diverge after
the first key on every one of 20 edits. Both approaches execute all
19,520 remaining transition lookups.

## Interpolated heights

Compute the four bilinear weights and retain each unrounded numerator
including the rounding offset of eight. Store a weighted reverse link
only for a nonzero coefficient at a writable sample. Add each exact
weighted change before shifting right four bits, including for negative
heights. A shift of the rounded answer alone would lose small changes.
Rebuild the links and numerators after a width change.

In the sparse cell check 64 points each have four nonzero weights.
The competing index builds 256 links. This one performs 256 membership
checks and stores one link because only the first sample can change.
Three unit edits change the rounded output once. The other two reuse
the previous tuple. When almost every sample can change, the dictionary
probes may cost more than a direct array of links.

## Verification

Run `check.py` with the original `trial.py` and the challenger
`competitor.py` as its two arguments. The checks compare full histories
and exact types against direct evaluation, including both incremental
controls and the challenger. They cover seeds 1 and 2, tiny exhaustive
automata, wide tag collisions, repeated reads, threshold changes, width
changes, signed ties and packed arithmetic boundaries. Work counts above
follow from the named synthetic checks. They establish no elapsed-time
advantage or universal improvement.
