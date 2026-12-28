# Reusing stateful prefixes and interval endpoints

`candidate.make` accepts the original interval class, items, scanner, ordered
join and identity, with keyword arguments `width` and `states`. It implements
the trusted-input subset of the interface independently. Each instance owns
its current items, index and caches. An empty interval or zero repetitions
return the incoming state and supplied identity.

The scanner must be pure and obey the split law. Starting a second piece
with the first piece's exit state and joining the two contributions in order
must reproduce one scan of both pieces. Items and contributions are opaque.
All indexing uses integer positions, lengths and states. The engine requires
neither an inverse nor commutativity.

## Changes in locality

For up to 16 states, the engine remembers a recent interval per incoming state.
If the same start extends by at most a page, scan just the extension from
the saved exit state. A one-state scan can also prepend a page fragment.
A change of region replaces that state's remembered interval. Two generations
of up to 128 exact replies each cover short requests as well as long ones.

Misses spanning at least two pages accumulate credit in items. One array
length of credit admits a lazy segment tree. A node holds a single answer
for a one-state problem, a directly indexed vector for up to 16 states,
or a dictionary cleared before its seventeenth distinct entry. A miss
descends left first and passes the resulting state right. Whole-array
requests can use the clipped root directly.

For other indexed ranges, the highest differing bit of the first and last
page numbers identifies an interior page boundary. Cache the two adjacent
parts separately, including each entry state. A new combination of familiar
endpoints can then require just one join. The 256-entry part table clears
when it lacks room for two new entries. Missing parts use aligned tree
nodes and partial scans with absolute offsets.

Replacements commit in order. The first nonempty batch copies the backing
tuple to a list. An identical object can stay in place. Actual writes drop
the affected repetition banks, clear the part table and invalidate exact
replies and saved intervals overlapping the batch's bounding span. Cached
tree nodes lose all states along the edited paths. Invalidation can stop
at an absent node because caching any ancestor requires its present children.
Changing at least half the pages discards the tree and costs one array length
of credit, delaying readmission during broad changes. Clearing the instance
drops every summary and restores initial admission credit.

## Repeated positions

Each retained position has a row per reached entry state. A row grows through
consecutive powers of two. To double a power, append another copy starting
from its exit state. One-step scans always use the original absolute position.
Rows are addressed directly for up to 256 states and through a sparse map
above that. Each bank records up to 128 exact multi-step replies before
recycling them. For up to 16 states a shorter recent repetition can provide
a prefix when the remaining count requires fewer binary composition joins.

For S states, a cold repetition of count C takes at most S singleton scans
and O(S log(C+1)) power work. A warm power expansion uses at most one lookup
per set bit. An exact repeat can return without joining. At most 256 positions
are retained, further limited to floor(4096/S) with a minimum of one bank.
At capacity, hits refresh recency and admissions evict the oldest bank.

## Costs and checks

For B pages the tree takes O(B) references with bounded entries per node.
A cold range can scan every requested item and allocate the tree. A warm
part uses O(log(B+1)) nodes and up to a page of boundary items. Sparse edits
invalidate O(log(B+1)) nodes per touched page, plus bounded cache filtering
and the cost of releasing discarded data. These bounds assume ordinary
dictionary costs and exclude contribution sizes and callback work.

Run `python3 -B check.py /path/to/interval.py` on Python 3.10 or later.
Tests cover ordered affine composition, opaque unhashable values, absolute
offsets, sparse and dense edits, duplicate positions, clipped ranges,
empty operations, large counts, independent engines and saved answers.

The diagnostics count scanner calls, items passed to those calls and joins,
in that order. Both implementations receive the same operations.

| Stream | Original | Candidate |
|---|---:|---:|
| 384 growing queries across four states and two regions, with 96 writes | 384 / 9,408 / 0 | 384 / 384 / 376 |
| 400 shuffled intervals pairing 20 starts with 20 ends | 732 / 3,304 / 2,044 | 64 / 404 / 487 |
| 32 repeats of one position, each with count 2⁶³−1 | 1 / 1 / 2,046 | 1 / 1 / 124 |
| Eight identical whole-array reads over 16 pages | 1 / 128 / 0 | 16 / 128 / 15 |

The last stream exposes premature tree construction. Distinct endpoints,
rapid state churn and interleaved edits can also consume cache maintenance
without sufficient reuse. When joining costs more than scanning the saved
items, extending a prefix can lose. The counts omit interpreter, allocation
and cache bookkeeping costs.
