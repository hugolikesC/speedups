# Reuse gaps between recurring edits

This evaluator handles ordered interval scans, point replacements and
repetition of a single item. It targets streams that repeatedly read the
whole array after changing a few of the same positions. Call
`candidate.make(base, items, scan, join, identity, width=128, states=1)`.
The implementation works independently of the reference class passed as
`base`. Inputs must satisfy the interval contract. It omits validation and
assumes sequential calls, immutable items and contributions, a pure scan
with absolute offsets and integer states, and an associative ordered join
with a two-sided identity.

## Specializing a whole-array read

Suppose repeated batches edit positions 3 and 10 of a 20-item array. Keep
separate summaries for the unchanged ranges [0, 3), [4, 10) and [11, 20).
Scan items 3 and 10 individually. Each piece supplies the incoming state
of the next. A gap has a small vector indexed by its **incoming** state.
If item 3 changes the state entering [4, 10), use the corresponding slot,
computing it if absent. This preserves every contribution in order without
testing its value. The split law proves correctness by induction on pieces.

After a whole read, track changed positions in batches of at most eight
distinct changes and at most a quarter of the array. For up to 16 states,
prepare this partition when a batch stays inside the preceding set or
their union is small and contiguous. Group adjacent edited items into
one scan. Any write outside the partition's editable spans discards it.
The next batch can establish a different partition. Duplicate writes
apply in order. Only identical item objects may skip a write.

For H editable positions in R runs, a warm read scans H items and makes
at most 2R joins. The unchanged ranges need at most (R + 1) times the
state count in slots, filled on demand. Filling a new state can still
cost a complete scan. Setup sorts the small position set. The first
nonempty replacement copies the input tuple.

## Other operations and costs

A lazy binary tree over B blocks answers other long reads and supplies
missing gaps. Each node holds one pair, a short vector or up to 16 sparse
state entries. Short intervals use the scanner. A write invalidates the
leaf path up to the first absent node. A cached parent requires cached
children, so this stops safely. During repeated edits to the same spans
these paths often remain absent. Invalidation still costs up to O(log B)
per position. A batch touching at least half the blocks in a tree with
more than two blocks drops the tree and allows a direct whole scan.
There are O(B) tree slots and up to 64 exact interval replies.

Repetitions compose two equal-length powers at the original item offset.
A cold request of count C takes O(S log(C + 1)) node work for S states.
After each request, reaching a budget of max(8192, 64S) allocated state
slots or sparse entries clears the power cache. Retired entries can count
toward this budget. All storage bounds count references and exclude the
size of opaque results. Clearing the evaluator keeps the current items.

## Checks and limits

Run `python3 -B check.py PATH/TO/interval.py`. The checks use independent
ordered traces, opaque unhashable objects, changing states, huge counts,
partial blocks, interleaved instances and retained replies.

The diagnostic starts with a cold whole read over 2,051 items at width
64. Each subsequent batch changes positions 73 and 1481, or one position
per block in the dense case, followed by another whole read. The table
counts positions passed to the scanner and calls to join, including setup.

| States | Reads | Edits per batch | Reference positions | Candidate positions | Reference joins | Candidate joins |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 33 | 2 | 8,070 | 2,434 | 342 | 175 |
| 3 | 33 | 2 | 10,886 | 5,973 | 372 | 226 |
| 1 | 7 | 33 | 14,357 | 14,357 | 0 | 32 |

The dense case pays for building a tree on the first read and reuses
none of it. Moving edit sites, many distinct states or costly joins can
also make specialization unhelpful. These counts omit bookkeeping,
allocation, tuple copies and cache release.
