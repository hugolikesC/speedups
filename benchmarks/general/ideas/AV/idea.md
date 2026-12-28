# Sharing prefix folds across edits and unequal reads

Many clients queue requests against one small, ordered input. A read of length
*k* can serve later reads of every smaller size. After edits, an old suffix can
also survive if the new computation reaches the same state partway through.
The implementation uses both kinds of sharing in one pass.

## Contract

`shared(initial, events, start, step, policy)` returns an ordered list of replies
and work counters. Use a fixed sequence of N immutable items (0–64 here).
An event is a plain integer k in [0,N] or a pair (i,value) replacing item i.
Each read returns the complete left fold of the **current** first k items
starting at `start`. Caller order identifies the recipients. For example, with
addition from zero on (2,3), the queue `[2, (0,7), 1, (0,9), 2, 0]` returns
`[5,7,12,0]`. Even the short-lived value 7 must reach its reader.

Use a deterministic total step with a fixed immutable state type, such as
integers or fixed tuples of integers. Equality must imply identical observable
values and identical future behavior. Identity, callback counts, side effects
and stream timing are outside the interface. Mixing bool and int can violate
the equality rule. A partial answer such as a line number alone cannot stand
in for a cursor that also needs the column. Calls assume valid inputs.

## Where work disappears

`direct` starts over on each read. The stronger `prefix` baseline keeps all
prefix states up to a frontier, truncates at any earlier edit and fills only
as far as requested. `repair` keeps the old tail too. Below its high-water
mark, bit i marks a possibly broken equation
`states[i+1] = step(states[i], items[i])`.

* An edit marks its edge if previously computed. Repeated writes coalesce.
* A read repairs marked edges below k in increasing order. The predecessor
  is correct because every earlier equation holds. A changed result marks
  its successor if cached. An equal result lets the algorithm skip directly
  to the next independent edit. Other marks stay intact.
* Unseen positions extend the cache normally. A read ending during propagation
  leaves the next mark pending. At reply time all equations through k hold.

This invariant preserves every read without snapshots of the input. For
example, word wrapping can converge again after a line break, layered style
flags after an override, and a sequential job queue after idle time.

## Cost and online refusal

All methods copy N input references, scan W edits and R reads, assign W items
and append R replies. Direct calls the step D = sum(k) times. Cached methods
initialize N+1 state slots. Each step reads one item and one predecessor.
Stores equal calls minus equal-state hits. The experiment separately reports
frontier cuts, input marks, lowest-bit probes, repairs (bit removal and state
comparison), equality hits, successor marks, budget tests and switches.
Live storage is O(N) plus the R returned states for bounded item and state
sizes. Larger masks incur multiword costs.

Let P count prefix calls and C count repair or guarded calls. The earliest
pending edge, or the high-water mark if none, is always at least the prefix
baseline's frontier. Edits lower either frontier at most to the edited index,
and reads establish both through k. Thus each repaired or extended edge
belongs to the prefix baseline's work for that read, at most once.

The default `guard` credits only gaps skipped immediately after a matching
state, ending at the next mark, k or the cache limit, whichever comes first.
Those intervals are disjoint within a read and would have been recalculated
by the prefix baseline. Hence **C + credit ≤ P ≤ D**. No parallel baseline
or future requests are needed.

Let U count input marks + probes + repairs + successor marks + budget tests.
After a marked write or a read with pending work, switch permanently to
ordinary prefix caching if U exceeds 32 + 4 × credit. Preserve the prefix up
to the earliest mark. The constants are illustrative. One event can overshoot
by at most 3N + 3 units. Each repair needs a probe, a comparison and at most
one successor mark or extra credit probe. Allow one terminal probe, one test
and one final truncation probe. Therefore U ≤ 32 + 4(P − C) + 3N + 3.

These are operation counts. Against prefix caching, the cost of P − C avoided
steps and P − stores avoided writes must exceed extra mask, control, comparison
and budget costs after accounting for avoided truncations. U gives operations
different real costs equal weight. Against direct evaluation also charge
checkpoint initialization. Cheap steps, expensive equality or a single small
read can favor direct evaluation.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The first four rows each use 64 items, 72 edits and 385 replies. Each of
24 rounds supersedes one write, edits a distant item and serves 16 mixed
prefixes. The job answer is the final completion time, the layout answer is
the cursor, and the style answer is the resolved flags.

| Case | Direct calls | Prefix calls | Repair calls | Guard calls | Guard stores | Guard U |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Styles | 13864 | 1324 | 400 | 400 | 352 | 1344 |
| Layout | 13864 | 1324 | 646 | 1204 | 1199 | 532 |
| Jobs | 13864 | 1324 | 232 | 232 | 184 | 840 |
| Sum | 13864 | 1324 | 1324 | 1324 | 1324 | 112 |
| Dense | 576 | 576 | 576 | 576 | 576 | 35 |
| Cold | 1 | 1 | 1 | 1 | 1 | 0 |

Increasing summands never reconverge here. Eight full replacements between
nine full reads also defeat sharing. The cold case initializes 65 cache
slots for one step. The guard abandoned repair on layout, missing later
savings. The checks compare complete replies, including exhaustive short
queues and longer streams, without performance clocks.

The design draws on shared scans, memoized folds, incremental dependency
propagation, and early cutoff in build systems and incremental lexers.
The contribution here is the combination of sparse deferred repair with
a budget based on demonstrably skipped work. No novelty claim is made.
