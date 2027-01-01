# Share one ordered product across rotations of a repeated action

`candidate.make(base, items, scan, join, identity, *, width=128, states=1)`
returns a view supporting `query`, `repeat`, `replace` and `clear` on valid
interval inputs. It assumes immutable data, deterministic scans, exact
split equivalence and an associative join with a two-sided identity.
Only the state numbers, positions and lengths serve as keys. The method
uses object identity for exact reuse of opaque values. A different object
simply provides no such evidence.

## Repetitions

For a fixed position the callback defines a directed graph. Each state
has one successor and emits one contribution. The first revisited state
gives an anchor. For each state on the walk, store its distance and
ordered product T to that anchor. Store prefixes from the anchor and the
whole cycle product C. Walks that later enter this graph can use the same
anchor.

For example, with cycle edges a, b, c and anchor before a, eight steps
starting at b give `bc · abc · abc`. The first two steps reach the anchor.
When the walk reaches the anchor, subtract the distance, divide by the
cycle length and compose T, a power of C and the indicated cycle prefix.
Its endpoint is the final state. Only powers of the same C share a
table. Cyclic rotations need no commutativity or inverse.

Two exact certificates can remove more work.

* If joining T with C returns T itself, every number of whole turns
  leaves T unchanged. Any left extension inherits that fact. The final
  partial turn still matters.
* If the square of `C^t` returns `C^t` itself, exponents from t onwards
  repeat modulo t. If the square is the identity, they repeat
  modulo 2t from zero. The lower bits still matter in either case.

Without either certificate, one new closed walk takes at most S one-step
scans and O(S + log n) joins for S states and n visits. The engine squares
only the anchored product and caches requested four-bit windows of the
exponent. An already known route that reaches its anchor can reuse a
cached power with at most two further joins after its certificate check.
Exact replies are also cached. Before closure, growing walks can extend
their previous answer. Probes for closure grow geometrically and shorter
walks share power-of-two fragments. A long unseen path with no repeated
state can require every step.

## Intervals and edits

In a one-state scan, static block ranges crossing the same binary split
share left and right products grown outwards on demand. Joining those
disjoint arms takes one call once covered. Partial edges and queries
shorter than two blocks use the original scan with absolute offsets on
a miss. Longer whole-array queries use a binary tree. After an edit,
the split tables retire and aligned tree nodes serve arbitrary ranges.
Dirty children refresh before their parents. If the old contribution
survives by identity, that branch needs no further propagation. Edits
take the last value at each position and retire its action graph.
Multi-state array queries use the supplied base class. Repetitions use
the graph for all state counts.

## Reproduce the checks

Run `python3 -B check.py interval.py` with Python 3.10 or later, supplying
the path to the trusted reference module as the final argument. The tests
compare ordered affine maps against direct evaluation and independent
full-state squaring. They also cover all 27 successor graphs on three
states with fixed emissions, opaque unhashable objects, exact types,
mixed edits and saved replies.

Each cell below counts items handed to scans, scan calls and join calls,
in that order, from a fresh instance. The counts include discovery and
maintenance. They exclude Python bookkeeping, allocation, callback cost
differences and result storage.

| Workload | Reference | Candidate |
| --- | --- | --- |
| 41 starts, ten transient states, 31-state ring, 2⁶³−1 steps each | 41 / 41 / 5084 | 41 / 41 / 239 |
| Same graph, 64 queries with random starts and lengths below 2⁶¹ | 41 / 41 / 4098 | 41 / 41 / 1385 |
| Open walk from 48 through 119 steps | 119 / 119 / 317 | 119 / 119 / 118 |
| Same counts in reverse | 119 / 119 / 317 | 119 / 119 / 317 |
| Absorbing prefix, 2⁶³−1 steps | 2 / 2 / 185 | 2 / 2 / 1 |
| Absorbing product, 2⁶³−1 steps | 1 / 1 / 124 | 1 / 1 / 1 |
| 128 static ranges crossing one split | 3528 / 132 / 905 | 1024 / 128 / 253 |
| Full view and 64 changes to right siblings | 2552 / 192 / 568 | 1536 / 192 / 191 |
| One cold full query | 1024 / 1 / 0 | 1024 / 128 / 127 |

The last three examples select the first present value. Other joins may
allocate fresh objects and propagate every change. One-off full queries
pay for tree construction. Dense edits can force broad refreshes, even
outside the next query. The first effective edit copies the input.
For known addition, a specialist can multiply instead of assembling
cycle powers. The opaque callback contract supplies no arithmetic rule.

Static arms can retain O(B log(B+1)) products for B blocks. Tables are
local to each instance. There are at most 512 active positions and 256
recent answers per position, plus 256 range replies. Per position, a
state can have at most 63 fragment sizes. Each discovered cycle holds
its prefixes, at most 63 powers and a bounded product cache. Clearing
tables or cycling through many positions can discard useful work.
Counting entries gives no bound on the size of an opaque contribution.
