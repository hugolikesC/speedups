# Demand-driven interval summaries

`candidate.make` accepts the interval factory and the original items, scan,
join, identity, width and state count. It uses its own storage. Inputs are
trusted. A scan must obey the ordered split law, contributions must be
immutable and join must be associative with a two-sided identity. Only
indices and integer states serve as keys. No inverse or commutativity is
required.

## When to build and retire summaries

* **Read ranges.** A one-state scan can reuse a subrange at any entry.
  Start with direct scans. On eligible misses add the interval length
  minus two possible edge blocks. Activate when this sum reaches the
  length of the enclosing observed range. Disjoint reads alone cannot
  trigger activation. An edit discards this read index and its history.
* **Repeated range after edits.** Retain the last uncached range of at
  least two supplied widths with its incoming state. Mark changed blocks
  relative to its start. Only a return to that range pays for repair.
  Split towards the edits, scanning an untouched sibling as a single
  piece the first time it is needed. Reuse a clean subtree only when its
  entering state still matches. Always feed the left result into the
  right child. Retire the tree on a different long miss or when marked
  blocks at their nominal width cover more than a quarter of the range.
* **Repeated item.** One visit goes directly to the scanner on a miss.
  Larger requests learn single transitions at the original offset. When
  a state recurs, retain a path to a cycle anchor, ordered cycle prefixes
  and one shared list of powers of the whole cycle. Concatenate the path,
  complete laps and final prefix. Different phases share the same powers.
  For requests ending before the anchor, keep one growing prefix per item.
  A competing known phase can build power-of-two spans on demand.

For indexed reads, the highest differing bit of the first and last whole
block numbers identifies their separating midpoint. Cache the left suffix
and right prefix by level and endpoint. To extend a missing side, remove
the lowest set bit of its distance to the midpoint, then combine that
aligned segment with the inner result in spatial order. The two sides are
disjoint. A hit on both needs one interior join and at most two direct
edge scans. No query scans positions outside its bounds.

## Costs and limits

Read blocks start at one quarter of the supplied width rounded up. Let M
be the original block count at the supplied width. Double the read block
size until the new block count B satisfies
`B * (B.bit_length() + 2) <= max(8192, 4 * M)`.
Across a read epoch there are fewer than 2B distinct aligned segments
and O(B log(B+1)) endpoint summaries. A cold repair may scan the whole
range. Repeated changes to one block of a stateless range then need at
most one block scan and logarithmically many joins. Scattered edits,
propagating state changes and alternating ranges can lose that locality.

For S states and count C, discovery takes O(min(S,C)) transitions and
whole laps need O(log(C+1)) joins. A short prefix can still take linear
work in its length. A new orbit cache starts on the next multi-step miss
after more than max(512, 4S) transitions have been stored. Powers have
at most 63 levels. Exact range and repetition caches hold at most 512 and
1,024 replies. An edit retires the edited atoms and clears exact replies.
Only identical item references can skip a write. The first nonempty
edit also copies the backing tuple. Clearing drops
all learning and preserves the items. Costs include releasing retired
entries. Large contribution objects can dominate memory and join work.

## Reproduction

Run `python3 -B check.py /path/to/interval.py`. The checks include opaque
items, ordered results, empty inputs, state changes, duplicate edits,
clearing and retained replies. Each cell below lists scanner calls,
positions sent to the scanner and joins. These counts exclude interpreter,
allocation and lookup costs.

| Sequence | Reference | Candidate |
|---|---:|---:|
| Cold 31-state cycle, maximum count | 31 / 31 / 1886 | 31 / 31 / 132 |
| Full read and two changes to the same position | 66 / 8256 / 69 | 9 / 8256 / 12 |
| Three nearly full reads | 66 / 8253 / 69 | 11 / 8205 / 10 |
| Warm cycle, decreasing counts from one phase | 0 / 0 / 42 | 0 / 0 / 28 |
| Warm cycle, 14 different phases before the anchor | 0 / 0 / 42 | 0 / 0 / 104 |

The last case exposes a tradeoff. The reference already built the short
powers during the cold call. Deferred construction pays for them later.
