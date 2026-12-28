# Ordered reductions from both ends

`candidate.make` accepts the interval factory arguments for trusted inputs.
It builds its own evaluator. Use deterministic, non-reentrant callbacks
on immutable items. A scan of adjacent pieces must equal a scan of their
concatenation when the first outgoing state enters the second piece.
Contributions need an associative ordered join and a two-sided identity.
The evaluator indexes only positions, lengths and integer states.

## Repeated positions

One fixed position induces a function from states to states, with a
contribution on each edge. Follow the path from the requested state until
the count runs out, an indexed route is reached or a state repeats.
The repeated state becomes the anchor of its cycle. Fold forward to get
every prefix from the anchor. Fold backward to get each suffix leading to
it, always prepending an earlier edge. Incoming paths can share the same
suffix. The scan offset stays fixed even after many visits.

For example, on a cycle A, B, C anchored at A, eight visits from B give
the suffix B C, two complete A B C turns and no tail. The final state is A.
A ninth visit adds the prefix A and ends at B. The symbols here name
outgoing edges. No join is reversed, cancelled or assumed commutative.

Only the anchored rotation needs powers of two. Every starting state in
the component can use them. If the request ends before reaching the
anchor, follow just the requested edges. A cold repetition of length N
with S states takes O(min(N, S) + log(N + 1)) work for compact summaries.
A known route reaching the anchor needs at most logarithmic work, with
the last few whole-turn products cached. Short interior requests can
still be linear in their length.

## Editable intervals

Scan partial boundary blocks at their absolute offsets. For a static
interior of whole blocks, the highest differing bit of its first and last
block numbers identifies a shared split. For example, blocks 3 through 6
split before block 4. Follow the left side forward to learn actual entry
states. Fold that path backward into suffixes ending at the split. Extend
right prefixes from the state obtained there. Matching suffix and prefix
entries need one join, even for a new endpoint pair. This takes no inverse
transition and does not speculate on all possible states.

Full ranges use a balanced tree sharing the same leaves. Sparse edits
retire affected paths, all split summaries and exact replies. The first
long partial range after such edits selects intact tree spans from both
ends and combines them in forward order. Changing at least half the blocks
clears the tree and sends the next long query directly to the scanner.
Short ranges also use a direct scan. Replacements are sequential and only
identical item objects are skipped. An edited position loses its orbit.
Clearing removes all summaries and retains the latest data.

Cold ranges may read every position. New entering states can require
fresh summaries all the way to the right. With B blocks, sparse edits
walk at most one logarithmic path per changed block plus the cost of
releasing invalidated summaries. The first nonempty edit also copies the
input tuple into a list.

Exact caches hold at most 128 ranges and 256 runs. After a query the
tree and split tables together retain at most max(8192, 4B) summary
entries. Orbit tables retain at most max(8192, S) distinct step entries,
with at most one route per step and at most 63 powers and eight recent
products per cycle. Overflow drops tables, so later calls may rebuild.
The bounds count entries, not bytes. Long copied strings can make a
table of prefixes and suffixes quadratic in storage.

## Checks and limits

Run `python3 -B check.py path/to/interval.py` with Python 3.10 or later.
The checks include opaque ordered traces, duplicate edits, clipping,
interleaved engines, cleared caches, saved replies and huge counts.
The diagnostics count callback work with a 31-state cycle. Each method
starts cold and returns the same complete answers.

| Requests | Reference scan positions | Candidate scan positions | Reference joins | Candidate joins |
|---|---:|---:|---:|---:|
| Maximum repeat count from each of 31 states | 31 | 31 | 3,844 | 201 |
| 256 aligned ranges sharing a split and entry states | 436 | 248 | 1,582 | 316 |
| Same unaligned range from 31 distinct states | 4,960 | 4,960 | 1,200 | 1,240 |

The last case gets no state reuse. Path discovery, indexing, allocations,
slices and cleanup are additional costs outside these counts. Cheap
callbacks, infrequent requests and repeated invalidation can favor a
plain scan or a domain-specific routine.
