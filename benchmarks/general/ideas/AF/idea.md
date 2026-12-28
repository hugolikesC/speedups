# Reusing rejection decisions across different branches

For a stream of requests, keep two rectangles that certify the common inactive
answer. On a miss, learn bounds while running the ordinary program. Join
neighboring rectangles even when they came from different paths. Return rare
active results immediately and leave the two slots available for rejections.
An identifier can be new, reused or shuffled. It never enters a certificate.

## Contract

Use `decide = Regions(program)` and emit `(ident, decide(x, y))` for each row
in input order. The direct implementation emits `(ident, program(x, y))`.
The inputs are unsigned 32-bit integers. A pure, terminating program may
observe them **only** as `x < cut` or `y < cut` for plain integer thresholds
in [0, 2³²]. A threshold may depend on fixed data and previous outcomes.
The result is a bounded plain integer code determined by those outcomes.
Zero means inactive. Start a new instance if the program or its fixed data
changes. Rows require no edit log, ordering guarantee or stable key.

This is an audited programming restriction. The Python wrappers do not enforce
it in full. Raw arithmetic on inputs, identity tests, changing tables, side
effects and payload-dependent tie rules invalidate the argument. For example,
a direct return of x would vary inside an apparently unconstrained region.

## Proof and policy

A traced call starts each axis at [0, 2³²). A true comparison lowers its
exclusive upper bound to the smaller of the bound and the cut. A false one
raises its inclusive lower bound analogously. At every point in the final
rectangle the first comparison agrees. Inductively the same computations
produce the same next cut and outcome, hence the same complete result.

For two same-code rectangles touching in x, use their combined x span and
the **intersection** of their y spans. Every point belongs to at least one
proved rectangle. Exchange the axes for a horizontal boundary. The code
also requires a shared transverse endpoint and inclusion of the new point.
This keeps at least one old or new rectangle whole and prevents losing
both extremes of two partially overlapping spans. A join can still give up
some covered points. Lost coverage causes future misses only.

Taking the enclosing rectangle is wrong. Suppose the rule for code 0 is
y below 3 when x is below 10, and y below 6 otherwise. Observations
(0, 0) and (10, 1) can safely cover all x for y below 3. Their enclosing
rectangle would incorrectly accept (0, 4).

Probe the most recently used rectangle first. On a miss trace once. Skip
admission for nonzero results by default, protecting both common regions.
Otherwise try each saved rectangle in order for a join. If neither works,
insert the candidate, evicting the older of two when full. After eight
consecutive misses run the next 32 requests directly, then retry. All
policies use only current and past observations.

## Evidence and accounting

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with CPython 3.10+. The three fixed programs respectively select the first
canvas item containing a point, detect overflow after greedy word wrapping,
and test reachability through aisles with clearance limits. Each constructs
its ordinary table once for both methods (64 rectangles, 56 advances, or
186 arcs). The cache starts empty. Neither method builds an auxiliary index.

Each workload has 2,048 distinct coordinate pairs and 1,024 IDs reassigned
on a second pass. The first pass sweeps x. The second visits a permutation
with changed y. Only 16 rows are active per workload. Checks compare every
ordered result, including zeros. The harness also replays each baseline
call with instrumented inputs to count threshold tests. This extra validation
is outside both algorithms. The small-grid check enumerates rectangle pairs
and confirms that joins introduce no unproved points.

| Program | Direct calls | Calls with reuse | Direct thresholds | Traced thresholds | Probes | Joins | Comparison bound |
|---|---:|---:|---:|---:|---:|---:|---:|
| Canvas | 2,048 | 80 | 200,200 | 7,328 | 2,673 | 62 | 26,415 |
| Paragraph | 2,048 | 119 | 129,650 | 7,933 | 2,666 | 101 | 28,260 |
| Freight | 2,048 | 80 | 364,050 | 16,129 | 2,676 | 62 | 44,029 |

Together the two slots avoided 5,865 of 6,144 program calls, with no
bypasses. Disabling joins (`-separate`) avoided 2,818. Admitting active
codes as well (`-all`) avoided 2,820. The two changes were tested separately.
First-pass locality lets the default policy keep two broad regions through
the subsequent permutation.

The experiment reports exact counts of hits, traces, direct bypasses, threshold
tests, rectangle probes, join attempts, joins, promotions and dropped active
regions. Each trace uses two temporary axis objects, one bound update per
threshold and a five-field candidate. Each join produces a new five-field
tuple. The number of fresh insertions is traces minus drops minus joins. Every
insertion after the second evicts one entry. Persistent proof storage is
at most ten bounded integers, plus the two-entry list and constant policy
state. The program, its ordinary scratch space and diagnostic counters are
separate. Every row must still be read and emitted.

The comparison bound is twice the traced threshold count plus bypass
thresholds, four per probe, thirteen per join attempt and four per successful
join. This includes bound tightening, endpoint tests and min/max comparisons.
It counts data comparisons only. It excludes control, program-internal work
unrelated to thresholds, Python dispatch, allocation and bookkeeping. A
trace executes the original path plus one wrapper call per threshold. Reuse
pays if the work of skipped program calls exceeds all probe, trace overhead,
maintenance and policy costs. Worst-case time remains linear in requests
plus the work of the direct calls, with extra constant factors.

## Context and limits

Permuting both passes (`-shuffled`) on the identical multiset gave **zero**
hits in all three applications. Each ran 416 traces and 1,632 bypasses in
addition to scanning the stream. In `bands`, three active codes out of four
keep causing new traces. In `one-test`, even 2,031 hits lose on comparisons.
Each hit takes at least four guard comparisons to skip a single threshold.
Use the direct function for such cheap decisions. The cooldown addresses
misses and cannot recognize unprofitable hits.

Path conditions in symbolic execution, guarded specialization, memoization,
interval arithmetic and cache admission policies are established techniques.
The combination tested here uses two result regions, restricted joins and
admission biased toward inactive requests. No novelty or elapsed-time claim
is implied. A purpose-built spatial index, precomputed layout thresholds or
a reachability frontier may be preferable when preprocessing is affordable.
