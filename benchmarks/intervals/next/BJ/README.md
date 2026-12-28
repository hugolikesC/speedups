# Sharing ordered products across starting states

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the four interval operations for trusted valid calls. It uses
its own index and accepts the reference class for interface compatibility.
Inputs are immutable, scanners are pure and split consistently at absolute
offsets, and the join is associative with a two-sided identity. Only states,
indices, counts and cache metadata guide computation.

## One anchor per cycle

A repeated position keeps the same absolute offset on every step. For
that position, scanning its singleton from a state gives an edge to
another state and an opaque contribution. With S states, a walk of at
least S steps must encounter a repeated state. Follow new edges until
a vertex repeats or an existing route is reached.

Choose the first repeated vertex as a fixed anchor for the new cycle.
Record each vertex's distance to the anchor, the vertices around the
cycle and ordered prefix products starting there. Compute a product
leading to the anchor only when a request needs it. A backwards walk
prepends edges to a known suffix and saves each newly completed suffix.
Branches entering the same component reuse the cycle and its anchor.

For a count c reaching the anchor at distance d, divide c − d by the
cycle length. Join the path to the anchor, the requested number of whole
laps, then the remaining prefix, in that order. For example, suppose a
cycle visits A, B, C with respective edge contributions a, b, c and
anchor A. Six visits from B give the ordered product bc, then abc,
then a. A rotated product need not equal the original. Anchoring makes
the middle product reusable without inversion or commutation.

Only one list of squared lap products is needed per cycle. With constant
cost callbacks, a fresh long repetition takes O(S + log c) work, including
at most S singleton scans. Within a retained component each edge and
each path suffix is constructed at most once. Once its suffix is ready,
a start needs at most two further joins around a cached lap multiple.
A new multiple costs O(log c) work. A short walk with no known route,
or a walk stopping before its anchor, uses lazy state-indexed doubling.
That branch can still require O(S log(c + 1)) node work.

## Array queries and maintenance

The array uses a lazy binary tree over blocks. An interval consumes its
left fringe, aligned groups of complete blocks and its right fringe in
order. A final block can be clipped. Every group feeds its outgoing state
to the next. Short queries scan directly. The first longer query allocates
O(B) slots for B blocks. A cold query can read its entire range, while
a covered query uses O(log(B + 1)) group lookups plus at most two fringes.

A first edit batch copies the input to a list. Each changed position
retires its action, all exact range replies and the containing block's
cached ancestors. An empty tree cell stops that walk because every cached
parent was computed from its children. Identity-equal items can skip
a write. Other replacements are applied in order without comparing values.
Clearing discards both indexes and keeps current items.

State spaces of up to 64 states use direct addressing. Larger ones use sparse
rows. Array cells retain at most 64 states each. Exact range replies,
exact repetitions per position and lap multiples per cycle use separate
caches of 64, 128 and 16 entries, cleared on overflow. At most 128 action
positions and max(4096, S) observed edges survive a call. Discarding a
generation can release all those entries at once. Each edge can support
up to 63 doubling levels and each cycle up to 63 powers. Contributions
can themselves be large, so entry bounds alone give no byte budget.

## Replay

Run `python3 -B check.py path/to/interval.py` on Python 3.10 or later.
The tests compare ordered traces, opaque values, arbitrary replacements,
retained replies and huge repetitions. An independent finite-map oracle
tracks a state and an input label through the walk until the pair repeats.
The final two examples count singleton scans and joins including setup.

| Cycle and workload | Reference scans / joins | Candidate scans / joins |
|---|---:|---:|
| 31 states, one request per start, each of length 2⁶³ − 1 | 31 / 3,844 | 31 / 201 |
| 32 states, two requests of length 32 from starts 0 and 16 | 32 / 32 | 32 / 47 |

In the second case, doubling can reuse both half cycles. The anchored
method constructs suffixes to answer the second rotation. Short runs,
disjoint cycles, frequent edits and a changing working set can also
leave little shared work. These counts exclude indexing and allocation
and do not predict elapsed time.
