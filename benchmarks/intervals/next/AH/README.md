# Reusing ordered products around shared boundaries

The evaluator moves work that recurs at many endpoints into the first
request that needs it. It implements the four trusted operations on valid
inputs. The factory accepts the original class for interface compatibility.
The implementation is independent and has no shared mutable state.

A scan must be pure and deterministic at its absolute offset. A left
scan's final state starts the right scan. Contributions combine in order
by an associative operation with a two-sided identity. Items and results
must be immutable. Cache keys use only positions, counts and integer
states. Object identity can establish unchanged values without examining
their contents.

## Intervals

An exact interval hit returns its saved pair. After long misses totalling
four block widths, subsequent misses of at least two widths can share
work. Edits reset this admission rule.

For one possible state, the highest bit where the first and last interior
block numbers differ determines a boundary between the two blocks.
At this boundary, grow suffixes to the left and prefixes to the right
on demand. Prepend a block on the left and append on the right. The two
selected summaries are adjacent and disjoint. Join them once, then
include up to two partial edges in order. An edge has a unique endpoint
and direction. Each full block needs one scan per unchanged period.
Across B blocks the disjoint sparse table can store O(B log(B+1))
summaries. Once the needed spans exist, a miss uses at most three joins.

With multiple states, split at a boundary between items. Save both
subqueries with their true incoming states. Different requests can then
share either exact half. A new endpoint may require a long scan.

## Editing

The first nonempty edit batch copies the input tuple to a list. Apply
edits in order and collect distinct dirty blocks, discarding interval
answers, edges and split summaries on change. Retire repetition data for
each changed position. A cold whole-array query can scan directly.

For repeated stateless whole-array requests with sparse edits, build
flat levels of adjacent block pairs. Carry an odd final child unchanged.
Repair dirty leaves once when next needed, then combine each affected
parent at most once per level. Stop propagation where the returned
object is identical to the saved one. Repairing d blocks costs at most
d scans and O(d log(B+1)) joins after construction. A whole-array miss
with at least half the blocks dirty drops the levels and scans directly.

## Repetition

One position induces a deterministic graph on states. Follow its edges
at the original offset until the requested count, a known path or a
cycle. Runs of up to eight steps can walk directly. Pick one entry per
cycle. Save products leading to that entry, prefixes starting there
and powers of the full lap. A request reaching the entry therefore
combines its lead, whole laps and trailing prefix in that order. This
works even when rotating the operands changes their product.

For S states and count c, discovering a cycle and powering a lap costs
O(S + log(c+1)) callback operations. All starting phases share the
powers and up to 16 recent lap products. Ending before the chosen entry
can still require up to S steps. Each of at most 128 resident positions
keeps up to 128 exact nontrivial replies plus graph data linear in the
states reached for 63-bit counts. Interval and edge caches reset near
2,048 and 1,024 entries respectively. Cache resets release references
and can cause repeated construction. Summary sizes, tuple copies, state
lookups, joins and result disposal also matter.

## Checks

Run `python3 -B check.py path/to/interval.py` on the trusted reference.
The checks include opaque ordered traces, offsets, duplicate edits,
empty intervals, nullable contributions, interleaving and saved results.

* For 44 starts on a 37-state cycle with seven states feeding it, each
  requesting 2⁶³−1 steps, the reference used 44 scans and 5,456 joins.
  This evaluator used 44 scans and 283 joins.
* On 256 crossing ranges of 2,048 items with width 16, both scanned
  4,032 items in 127 calls. The reference used 2,150 joins and the
  disjoint table used 379.
* On 32 changes to right children with a left-biased join, each engine
  made 97 scans. The reference made 281 joins and identity pruning made 95.
* In an adverse set of 24 stateful ranges with moving endpoints, calls
  to scan fell from 297 to 47 while scanned items rose from 6,472 to
  48,552. Fewer calls can cost more when callbacks do work per item.
