# Reuse both ends of an ordered interval

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
accepts the reference class as `base`. Call `query`, `repeat`, `replace`
and `clear` on the returned engine. Inputs must be valid. The scan must
respect concatenation with absolute offsets, and the contribution operation
must be associative with the given identity. Neither order nor multiplicity
may be discarded. Items and contributions stay opaque.

## Range boundaries

With one state, each side can be evaluated independently. A flat segment
tree stores contributions directly, avoiding a dictionary key and a result
pair at each internal node. On a long range miss, the initial traversal takes whole
nodes from both ends, appending on the left and prepending on the right.
Partial first and last blocks use cached scans keyed by endpoint and side.

Starting at the fourth long partial range miss between edits, the engine
can build a lazy disjoint sparse table. The highest differing bit of the
first and last complete block numbers determines a midpoint. Grow suffixes
to its left and prefixes to its right only as far as requested. Each
extension takes one block and at most one join. Once present, two entries
and one ordered join cover the interior, even if this particular pair of
endpoints has never been requested.

The first nonempty edit copies the tuple into a list. Replacements commit in order
and invalidate affected tree paths, the range caches and the affected
repetition indexes. If consecutive changes stay in one block of a larger
tree, a whole-array query saves the unchanged prefix and suffix around it.
Further such edits need at most one block scan and two joins for the next
whole answer. A change elsewhere abandons both outer summaries.

The tree holds fewer than four slots per block. Additional limits are 256
exact replies, 512 edge scans and 4,096 directional entries. If an extension
would exceed its limit, the engine uses the tree. A warm tree fold uses
logarithmically many nodes. Cold construction can scan every item. For
multiple states, ordinary range queries delegate to the supplied evaluator
because a right-hand scan needs its incoming state.

## Repetition boundaries

At one position the next state is deterministic. Follow reached states
until the count runs out, an existing path is reached or a state repeats.
Choose that repeated state as a cycle anchor. Walking backward through the
path records the distance and ordered contribution to the anchor. Walking
forward around the cycle records prefixes from the anchor.

A long request consists of a path to the anchor, complete circuits and a
final prefix. Only the complete circuit needs binary powers, shared by all
starting phases of that cycle. A request ending before the anchor follows
individual steps. Each scan keeps the original item offset.

For S states and positive count C, discovery and composition use
O(min(S, C) + log(C + 1)) operations under ordinary dictionary costs.
The engine retains at most 64 positions, with O(S) reached-state entries
per position and at most 63 powers and 16 cached products per cycle.
`clear()` drops all derived state while retaining edits.

## Checks and tradeoffs

Run `python3 -B check.py path/to/interval.py` with Python 3.10 or later.
Checks include unhashable opaque objects, noncommuting contributions,
clipped blocks, repeated edits, empty ranges, retained answers and the
largest allowed repeat count. The script also prints callback counts.

The following counts include initial construction. Each cell gives the
reference count followed by the candidate count.

| Stream | Scan calls | Items scanned | Joins |
|---|---:|---:|---:|
| 256 crossing ranges | 65 / 64 | 904 / 512 | 1,594 / 384 |
| Same ranges inset one item at both ends | 573 / 94 | 4,456 / 720 | 1,837 / 884 |
| Initial whole query and 64 local edits with queries | 128 / 128 | 1,528 / 1,024 | 441 / 199 |
| One repeat of 2⁴² − 1 steps on a 31-state cycle | 31 / 31 | 31 / 31 | 1,214 / 104 |
| One cold whole query | 1 / 64 | 512 / 512 | 0 / 63 |

These synthetic examples count callbacks and omit interpreter and cache
maintenance costs. The cold query exposes the cost of splitting a single
scan. Frequent changes across blocks discard directional work. Short walks
on long paths can repeat discovery. Entry limits bound references only.
Large contributions can make materializing successive prefixes expensive
in both space and copying.
