# One interval can clear a whole source fan-out

A new viewport width can leave every layout breakpoint unchanged. Checking one
interval for the width can then skip visiting every widget. The same method
applies to pricing tiers before fee calculations and to target selection before
assembling build plans. All three examples in `experiment.py` are synthetic.

## Contract

`Pipeline(sources, width, classify, stages, mode="gate")` takes a fixed vector
of plain integers and a positive number of independent lanes. For lane i,
`classify(i, read)` returns a key. Each stage transforms the preceding value
with `step(i, value)` in the supplied order. The initial `answer` and every
`apply(edits)` result are complete immutable tuples in increasing lane order.

Each sequential batch supplies distinct, canonical, zero-based slot indices
and their replacement values. All edits take effect together. With snapshots
alone, finding edits costs an additional full source comparison per batch.
Only the classifier sees sources, exclusively via `read(s)` for the integer
or `read(s, k)` for the Boolean comparison against an integer cutoff, x < k.
It may choose later reads and cutoffs from earlier observations.

Callbacks are pure, deterministic and non-reentrant. They retain no reader,
observe no other mutable inputs and produce immutable values. Equal keys must
be interchangeable throughout the lane. For example, a type-sensitive stage
cannot rely on Python equality between True and 1. Side effects, required
invocation logs and dependencies across lanes are outside this contract.

## Certificate and repair

* Record an inclusive interval per observed lane/slot pair. An exact read
  permits only x. A true comparison permits values through k − 1 and a false
  one permits values from k onward. Intersect repeated observations.
* Keep a reverse reader index. A slot's extra interval must contain its current
  value and lie inside every active reader interval. An edit inside it skips
  that entire reader list, even if the integer changed.
* On a miss, start the slot interval afresh, intersect the passing readers
  and queue failing lanes. After all edits, classify each queued lane once in
  order. Replace its links and intersect its new intervals into the slot gates.
  **Replace the links even if the key is equal.** Only a changed key requires
  running the lane's stages. Reuse the output tuple if no key changed.
* Removing an old link need not widen any other gate. Leftover restrictions
  can cause an extra miss. That miss repairs the interval from active readers.
  No scan of unrelated reader lists is needed to delete a restriction.

For a lane left out of the queue, every recorded observation matches on the
new vector. Induction in read order gives the same branch choices, cutoffs,
reads and key. For a refreshed lane, equal keys give the same suffix by
contract, even after taking a different branch. Every surviving restriction
contains the new value, and every new observation is intersected, restoring
the invariant. An equal branch switch without retracing would be unsound.
Switch from A to B while both are 2, then change B alone.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with CPython 3.10+. The first compares every full result across five modes.
The second checks all 729 ordered transitions on three ternary sources and
their returns against independent formulas, plus branch and fallback cases.

`direct` runs all lanes on any effective batch. `index` retraces all actual
readers of changed slots and compares keys. `edge` adds per-reader intervals.
`gate` adds the slot intersection. `auto` starts gated and can drop work.

Each row below covers 64 updates of 96 lanes with 16 stages. One source
changes per batch except in dense, where 96 change. Direct makes 6,144
classifier and 98,304 stage calls per row. Setup is separate.

| Trace | Index classifiers | Edge visits | Gate hits / probes | Gate visits | Gate classifiers | Gate stages | Gate meets |
|---|---:|---:|---:|---:|---:|---:|---:|
| Quotes | 6,144 | 6,144 | 60 / 64 | 384 | 4 | 64 | 404 |
| Layout | 5,764 | 5,764 | 60 / 64 | 4 | 4 | 64 | 16 |
| Build plans | 3,264 | 3,264 | 60 / 64 | 384 | 384 | 0 | 2,304 |
| Threshold sweep | 6,144 | 6,144 | 0 / 64 | 6,144 | 64 | 1,024 | 6,464 |
| Full flip | 6,144 | 6,144 | 0 / 64 | 6,144 | 6,144 | 98,304 | 36,864 |
| Flip then stable | 6,144 | 6,144 | 62 / 64 | 192 | 192 | 3,072 | 1,152 |
| Dense | 6,144 | 6,144 | 0 / 6,144 | 6,144 | 6,144 | 98,304 | 36,864 |

Key equality alone accounts for the stage savings in these examples.
Per-reader intervals avoid classifier calls. The extra gate specifically
saves reader visits. The build selector changes four times, moving 96
readers each time while producing identical keys. Some gate hits there
are on unused sources and save zero visits.

Initial construction always runs 96 classifiers and 1,536 stages and copies
96 output references. Quotes and builds read 288 slots with repetition,
layout 192. Indexed variants install that many links. Edge performs one
interval intersection per read, gate also one per installed link.

## Costs and failure modes

The script reports edits and effective writes, gate probes and hits, avoided
and actual reader visits, individual interval tests, attempted dirty-set
insertions, distinct classifier calls, source reads, interval intersections
(`meets`), link additions and removals, key comparisons, stage calls, tuple
reference copies and edges discarded on fallback. These units are unweighted.

With S slots, W lanes, D stages and E active links, logical storage is
O(S + W + D + E) plus values. A gate adds one pair per slot. Python dictionaries
can retain capacity and scan deleted entries after churn. In the worst case
reader tables can occupy O(SW) slots. For bounded integers and ordinary hash
tables, budget the reported operations, callback and value comparison costs,
plus sorting K distinct dirty lanes in O(K log(K + 1)). A changed key incurs
D stages and any changed lane incurs one shared W-reference tuple copy.
Dropping all indexes costs O(S + W + E) for compact tables.

For quotes, relative to edge, 5,760 avoided visits and their tests must pay
for 64 probes, 288 initial and 392 additional update intersections and slot
storage. Relative to direct, charge the entire index and trace maintenance
against the avoided classifier, stage and output work. Counts alone establish
no elapsed-time result.

A sweep crossing one reader boundary per edit pays 6,464 intersections
against 192 for edge. A single source flipping all tiers saves no stage calls.
After two effective batches, auto drops the gate if cumulative avoided visits
fall below probes plus extra update intersections. This unit-weight heuristic
reduces sweep intersections to 388 but misses later build-plan reuse.
After two consecutive full key changes auto discards all indexes and uses
direct. On full flips it visits 192 readers and releases 288 links. Both
decisions are permanent for that instance. Flip then stable exposes the risk,
with 98,304 stage calls for auto versus 3,072 for gate.

The design draws on dynamic dependency traces in self-adjusting computation,
early cutoff in incremental builds and interval reasoning in static analysis.
The combination tested here uses conservative slot intersections with lazy
widening. No priority claim is intended.
