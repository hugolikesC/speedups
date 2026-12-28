# Share one ordered cycle across starting states

`candidate.make` accepts the interval factory arguments and returns an
independent engine for valid queries, repetitions, replacements and clears.
It implements the operations locally. Construction retains the input tuple
and callbacks and computes size limits. It performs no scans or joins.

## Repeating an action

Fix an absolute position. Its one-item scan is a deterministic transition
on S states, with one contribution per edge. A walk of at least S steps
must revisit a state. On the first such request, follow edges until reaching
a known route or a repeated state. Cache each one-step answer at its actual
position. Use the first repeated state as the anchor of a newly found cycle.

Store the result of every prefix of one lap from the anchor and the
contribution of one whole lap. For each state leading to the anchor,
prepend its edge to the already known suffix in a backwards pass. Other
starting positions on the cycle get routes only when needed. Their edges
are already cached.

A route of length d followed by a cycle of length L splits a count n ≥ d
into the route, floor((n − d) / L) laps and a prefix of (n − d) mod L
steps. The route enters and every full lap returns to the same anchor.
Thus every start on that component can share the same repeated squares
of the lap contribution. Joining the three parts in order preserves even
noncommutative output. For example, starting at B on A → B → C → A, eight
steps produce BC, ABC, ABC when A is the anchor. Rotating a contribution
without accounting for the initial BC would change the result.

A new long walk needs at most S one-step scans and O(S + log n) total
discovery and power work. A known route needs at most logarithmic joins.
Exact answer hits need one position lookup and one answer lookup.
Short counts without a suitable route use lazy binary lifting. Every
power combines two equal-length walks with the second starting where the
first finished. The two strategies share single steps. Neither assumes
that contributions can be compared, inverted or decomposed.

## Ranges and maintenance

Short partial ranges use the scanner directly. A first large miss scans
directly. Subsequent misses can build an aligned binary tree, keyed by
incoming state and clipped at the right boundary. A cold query may read
the whole range. A warm cover visits O(log B) nodes and at most two
partial blocks for B blocks. Up to 256 exact range answers are kept.

The first nonempty edit copies the input to a list. Writes run in order.
Each edited position loses its action plan and all exact range answers
expire. Sparse single-state edits remove paths from touched leaves.
Multi-state or large batches drop the range tree. Clearing drops all
plans and indexes. Releasing cached objects also costs work.

At most 256 position plans are retained, reduced to floor(65536 / S)
if smaller, with a minimum of one. Each has at most 512 exact run answers,
up to 63 lifting levels per state, and up to 63 squares and 32 cached
lap totals per cycle. A range tree exceeding the larger of 16384 entries
or twice the padded leaf count is released after the query. These bounds
count entries. Large contributions can make storage and joining expensive.

## Replay

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with the trusted reference.
The checks include ordered transcripts, opaque objects, mixed operations,
saved replies and an independent formula for positional sums.

For a 31-state cycle and count 2⁶³ − 1, the first call used 31 scans in
both engines and 100 candidate joins versus 1886 reference joins. Including
all 31 starts gave 201 versus 3844 joins. A second identical sweep added
zero versus 1922 joins. At length and count 64, both cold calls used 64
scans and 63 joins. These counts omit dispatch, indexing and allocation.

Two sequential passes over 300 positions with one state and count 1024
exceeded the position budget. The candidate used 600 scans and 6000 joins
versus 300 and 3000 for the reference. Rapid edits, many positions,
short ranges and cheap callbacks can also outweigh reuse.
