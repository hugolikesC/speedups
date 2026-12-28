# Sharing ordered products by position and by state

`make(base, items, scan, join, identity, *, width=128, states=1)` accepts
the trusted interval API. The base argument is the supplied Interval class.
A scan consumes a nonempty tuple at its absolute
offset. A left scan followed by a right scan from the resulting state
must equal the unsplit scan, with immutable contributions combined in
order by a pure associative join with a two-sided identity. Empty operations
return their input state and the identity. Only valid inputs are supported. No cache is shared across
engines. Keys are positions, states and lengths. Opaque objects are reused
by reference.

## Repetition

Each position induces a deterministic transition on incoming states. Walk
only as far as requested, recording first visits. Revisiting a state proves
a cycle. Cache the product of each transient path to the cycle. A different
path reaching a known state reuses its continuation. Each observed transition
uses a singleton scan at the original index.

Store one canonical product for the cycle. A run crossing the canonical
boundary consists of an optional suffix, whole turns and a prefix. Double
the whole-turn product as needed and use the binary expansion of the turn
count. All phases share those powers even when changing the start of a
cycle would change the product. Short interior runs can still require a
linear fold, since removing a prefix is not generally defined.

With S possible states and count C, a cold call needs at most min(S,C)
singleton scans and O(min(S,C) + log(C+1)) control and join work. Once a
route is known, runs reaching a cycle boundary take O(log(C+1)) work plus
any newly requested suffix entries. Those entries are built once per
resident cycle. At most 128 positions retain maps, each with O(S) entries
for reached states plus bounded caches of 256 requests per position and
64 whole-turn counts per cycle. A replacement drops the edited position's
map. A stream rotating through more positions can evict useful work.

## Ranges and updates

Multiple-state ranges use the supplied base as a lazy fallback, including
its own bounded storage. Subsequent edits update both copies. Stateless
ranges keep at most 512 recent partial replies. Short misses scan directly.
Before edits, long partial misses contribute their complete tile counts to
the relevant level of a disjoint sparse table. A level is built only when
its demand exceeds the total number of complete tiles. One disjoint pass
therefore never builds it. The raw tile layer is shared across levels.
The highest differing bit of the first and last full tile locates a
midpoint. A suffix on its left and a prefix on its right cover that entire
interior in order without duplication. Build each requested level once.
A hit on an indexed level takes at most two edge scans and three joins.
For T tiles, setup across all levels takes one pass over the items plus
O(T log(T+1)) joins and slots. Tile size is at least the bit length of
the input length, keeping slot counts linear.

A cold whole-array request scans directly. After sparse replacements,
the next whole-array request uses a balanced tree of width-sized blocks.
Repeated partial requests can also activate it after a full array's
worth of block demand. Refresh touched leaves and
propagate changed references upward. If a join returns the identical
immutable object, no ancestor needs that change. Repeated writes are
committed in order. Dirty paths coalesce before evaluation. Touching half
the blocks retires the tree. Edited range interiors also use this tree,
with logarithmic decomposition. The first nonempty edit batch copies the backing tuple,
and the first tree build scans all items. Repairing D blocks among B costs
D block scans and at most O(D log(B+1)) joins.

Costs exclude callback internals and materialized contribution sizes.
Long strings can make even a small number of products expensive. Short
traces can end immediately after setup. Clearing an engine releases its
summaries and keeps the current items.

## Checks

Run `python3 -B check.py /path/to/interval.py` with a trusted copy.
Tests include independent ordered traces, unhashable values, absolute
offsets, converging paths, empty intervals, mixed mutations, engine
isolation, retained answers and a closed-form check up to 2**63 − 1.
Here each cell gives scanner items followed by join calls.

| Synthetic trace | Supplied evaluator | Candidate |
| --- | ---: | ---: |
| Eight runs on a 31-state cycle | 31 / 1927 | 31 / 177 |
| 90 overlapping ranges | 13688 / 689 | 13627 / 508 |
| 81 maxima with 80 single replacements | 13248 / 537 | 13248 / 219 |
| Four cold ranges | 11136 / 65 | 12307 / 257 |
| 90 ranges with three states | 21624 / 793 | 21624 / 793 |

The cold case stops after admitting a level. The sparse edit example
benefits from a join that returns a winning operand unchanged. A join
allocating a fresh result every time will propagate to the root. Counts
omit Python dispatch, indexing, allocation and release.
