# Sharing both ends of an ordered reduction

Use `candidate.make(Interval, items, scan, join, identity, width=128, states=1)`
for valid calls to `query`, `repeat`, `replace` and `clear`. The callbacks must
be pure. Splitting a scan at any boundary must preserve the final state and
yield exactly the ordered join of the two contributions, with the right
scan starting in the left scan's final state. The join needs a two-sided
identity and associativity. Contributions may be opaque and unhashable.

## Repeated actions

For one absolute position, repeatedly applying the same action traces a
path through a finite set of integer states. Each new state needs at most
one singleton scan at that position. Discovery stops at the requested
length, a repeated state or an already indexed path.

Choose the first repeated state as the cycle origin. Record the ordered
suffix from each cycle state back to the origin and each ordered prefix
from the origin. Extend the suffixes back through incoming paths. A long
request consists of the start's suffix, whole turns from the origin and a
prefix ending at the desired state. For example, starting at B on the cycle
A B C, ten steps give B C, two full A B C turns, then A B. The endpoint
is C. All three starts share the same powers of the complete turn.

Powers grow by squaring. For nearby turn counts, cache the product for
the largest multiple of 256 below or equal to the count and the product
for the remainder. Each cache entry describes complete turns starting at
the same origin, so these products concatenate in order without inversion.
A request ending before the origin folds its visited edges directly.

For S states and n visits, a cold call needs O(min(S,n) + log(n+1)) work
in scans, joins and expected dictionary operations. A known path reaching
the origin takes at most logarithmic work, with at most two joins when the
whole-turn product is cached. Short paths may still need linear work.
There are at most 63 powers and 128 cached products per cycle, plus 512
recent answers per touched position. A replacement removes that position's
history. Space can grow with both the number of touched positions and S.

## Ordinary ranges

For stateless ranges, scan partial edge blocks at their real offsets.
The highest differing bit of the first and last complete block numbers
identifies the aligned cut between them. Grow left suffixes and right
prefixes from this cut only as requested. Joining two stored pieces covers
the interior. A warm range needs at most three joins including the edges.
Editing a block truncates the affected sides of its enclosing cuts. A dense
change discards the cut cache. Up to 4,096 recent answers including partial
edges are cached between changes.

Whole-array requests use a balanced reduction over the same leaves. A
changed child propagates only while its contribution changes by identity.
With at least half the blocks dirty, scan the whole array directly. For B
blocks the tree has O(B) entries and the cut tables can reach O(B log(B+1)).
Costs include clearing obsolete entries. If the input state can vary, the
supplied Interval class handles ordinary ranges lazily because their right
sides depend on incoming state. Repetitions still use the cycle index.

## Checks and limits

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later.
The following counts include cold construction. Each cell gives scanner
calls, positions scanned and joins in that order.

| Trace | Supplied evaluator | Candidate |
| --- | ---: | ---: |
| 31 starts on a 31-state cycle, lengths near a trillion | 31, 31, 1707 | 31, 31, 208 |
| 64 distinct aligned ranges crossing a common cut | 63, 1872, 484 | 62, 992, 124 |
| One cold 880-item range | 1, 880, 0 | 55, 880, 54 |

These counts exclude Python dispatch, indexing, allocation and the cost of
each callback. A cold range, infrequent reuse or frequent invalidation can
make building the tables wasteful. Entry bounds count references. Growing
strings or other large contributions can dominate memory and copying.
This implementation assumes trusted inputs and omits validation and
reentry checks.
