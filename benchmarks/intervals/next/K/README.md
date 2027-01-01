# Reuse unchanged gaps in ordered reductions

`candidate.make(base, items, scan, join, identity, *, width=128, states=1)`
returns an independent engine for valid interval queries, repetitions,
replacements and clears. It ignores the supplied reference class. Items and
contributions can be unhashable. Scans must be pure and split exactly over
adjacent pieces. Joining contributions must be associative and have the
given two-sided identity. Order matters throughout.

## Whole arrays and small edits

A complete binary tree holds up to one summary per node in 2B slots
for B blocks, including an unused slot zero. With P the next power of two
at least B, the first leaves start at P and wrap from 2B back to B.
This puts the deeper leaves first and preserves input order without extra
leaves. For a partial query the shallow leaves each occupy two positions
on a virtual bottom level. Aligned subtrees and partial edges can then
be read left to right with the correct offsets and incoming states.

A first stateless whole query builds the tree on fresh multi-block data.
A batch of replacements updates the backing array in order and marks
each changed block once. Two sets process the affected parents one depth
at a time, so siblings share the path above them. If a recomputed contribution
is the very same immutable object, that branch needs no more work.

When whole-array refreshes repeatedly change the same few positions or
a subset, the engine can save each unchanged gap. It tracks at most
`B.bit_length()` positions. Consecutive edited positions form one run.
While changes stay inside those runs, the engine scans just their current
contents and joins the pieces in order. For d selected positions this costs
d scanned items and at most 2d joins per subsequent changed reply.

This shortcut applies only to stateless queries. A gap never includes a
pending edit. Every cached subtree used to construct it is therefore valid.
The engine keeps the affected leaves marked until it repairs or retires the
tree, including when switching to indexed partial queries. Editing a majority
of blocks can discard the tree. Stateful nodes retain only their last input
state and answer. A mismatch recomputes the node from left to right.

## Repeating one item

A deterministic state trajectory has a tail and a cycle. Each position has
its own transition cache. Once a cycle is reached, the engine uses one anchor
for every start entering it. It stores ordered contributions to the anchor,
prefixes from the anchor and powers of one complete turn. Thus even different
starting points can share powers without rotating a noncommutative product.
A request ending before the anchor simply follows cached transitions.

A cold count c on S states takes O(min(c, S) + log(c + 1)) transition and
join work for compact contributions. The engine retains at most 64 exact
range answers plus a stateless whole answer. Repetition storage resets above
a transition budget of max(4096, 4B, S), with up to 63 powers per cycle.
Replacing an item retires its repetition cache.

## Check the work

Run `python3 -B check.py path/to/interval.py` with a trusted reference copy.
The table counts callback inputs and calls for a 2,048-item sum at width 32.
Each edit changes position 1,008 and requests another whole sum.

| Phase | Engine | Items scanned | Scan calls | Joins |
| --- | --- | ---: | ---: | ---: |
| Initial query and two edits | Reference | 4,128 | 66 | 69 |
| Initial query and two edits | Candidate | 2,112 | 68 | 77 |
| Next six edits | Reference | 192 | 6 | 36 |
| Next six edits | Candidate | 6 | 6 | 12 |

For 2⁶⁰ visits to one item on a 31-state cycle, both engines scan 31 items.
The reference makes 1,736 joins and this engine makes 126.

A single whole sum is adverse. The candidate calls the scanner 64 times and
joins 63 times where the reference scans once. The first effective edit
also copies the input tuple into a list. Shifting edits, frequent state changes
and large contributions can make indexing expensive. The counts omit
allocation, copying, dispatch and the cost within each callback.
