# Sharing change schedules across queued requests

Two stages can handle entirely different values and still change in exactly the same pattern. For example, the sequences `[small, large, small]` and `[12, 40, 12]` both have the code sequence `[0, 1, 0]`. A stage consuming both has two argument tuples to evaluate. Its output must still occupy three positions.

The method groups equal **local arguments** across a queue. In the cabinet example all 256 designs differ. The 56 stages together need 112 calls, compared with 14,336 for whole-design caching and 1,841 for change propagation. Full per-stage memoization also needs 112 calls. The difference there is how much work it takes to find those calls and replay their results.

## Contract

`Pipeline(initial)` numbers its sources from zero. Each `add(fn, *parents)` names existing slots and returns a new slot. Supply a fixed tuple of observed slots and a list of atomic dictionaries mapping source slots to new values. A request sees its own patch and all earlier ones. Every request gets a tuple, even after an empty patch, an unchanged value or a reversal. Any source or intermediate result can appear in the observation tuple, including repeated positions.

```python
from experiment import Pipeline, run

g = Pipeline((0,))
cost = g.add(lambda units: 12 * units, 0)
rows, counts = run(g, (0, cost), [{}, {0: 1}, {0: 0}])
assert rows == [(0, 0), (1, 12), (0, 0)]
```

Use a fixed acyclic graph and a ready queue. Each slot holds plain integers, strings, bytes, None or shallow immutable tuples with a stable schema. Equality and hashing must be total. Equal values must be interchangeable to callbacks and observers, so equal output tuples may share storage. Exclude floats, mixed Boolean and integer keys, custom equality and identity-sensitive consumers. Callbacks must be total, deterministic and free of observable effects. Separate visible writes into separate requests. Waiting for new requests or reordering I/O falls outside the contract.

## How the grouping works

1. Record each source's changes. Compress adjacent requests with identical complete inputs, retaining their exclusive end positions. Call the number of resulting snapshots `E`. Number each source's distinct values in first-appearance order. A constant broadcasts a single value. Other sources have one class ID per snapshot.
2. Intern equal code vectors under small integer handles. For any stage, the **set** of its nonconstant parent handles determines which requests have equal arguments. Repeating or permuting parents and adding constants leave this equivalence relation unchanged. The plan records a lookup for the original argument positions so even subtraction works in the right order.
3. With one varying handle, use its classes directly. With several, zip their vectors and number only the combinations that appear. Cache that alignment by the set of handles. Invoke the stage once per observed binding using its own parent values.
4. If the outputs are all different, pass the joint schedule through unchanged. If some coincide, label the results and reuse the projection keyed by the joint handle and the class mapping. A constant result erases the entire schedule. Decode just the observed columns in order, expanding each snapshot to the required number of answers.

Assume each parent decodes to its fresh value. Equal bindings then imply equal values at every argument position. Conversely any unequal argument must have a different ID on an included axis. Each binding therefore needs one deterministic result. Relabeling preserves those results, proving the invariant by induction. Grouping complete snapshots avoids transient combinations inside a patch. The end positions restore all observations.

## Reproduce

Use Python 3.10 or newer with the standard library.

```sh
python3 -B experiment.py
python3 -B experiment.py --detail
python3 -B check.py
```

The demonstration compares complete lists against direct execution. The check separately runs every stage on every request, records the arguments actually passed by each method and verifies their expected per-stage order. It exercises simultaneous changes, duplicate and permuted parents, empty graphs, 255 through 257 effective snapshots, long runs of empty requests and 120 generated graphs.

## What was avoided

The first three workloads change 217 of 9,360 possible source positions. Two controls per program account for 185 changes. These are a 24-line quote with discounts and tax, an 18-section print preview with wrapping and pagination, and 16 grayscale tiles with adjustable black point and exposure warnings. The fourth enumerates eight independent cabinet options in reflected Gray order. Each option affects a cut list, area, trim and price.

| Workload | Requests | Stages | Direct calls | Snapshot calls | Dirty calls | Memo calls | Batch calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Invoice | 144 | 122 | 8,906 | 7,808 | 6,171 | 1,140 | 1,140 |
| Pages | 144 | 91 | 4,732 | 4,186 | 3,388 | 915 | 915 |
| Exposure | 144 | 82 | 5,494 | 4,264 | 4,398 | 642 | 642 |
| Cabinets | 256 | 56 | 14,336 | 14,336 | 1,841 | 112 | 112 |
| Total | 688 | 351 | 33,468 | 30,594 | 15,798 | 2,809 | 2,809 |

Direct execution already skips unchanged input snapshots. Snapshot caching also recognizes nonadjacent repeats of all sources together. Dirty propagation uses topological bit masks, visits a stage at most once per request and stops propagation on equal results. Memo adds a queue-lifetime cache of exact argument tuples at each stage. The batch and memo counts agree because each sees every distinct argument tuple at its first occurrence.

Memo gathered 31,117 parent values for argument keys. Batch gathered 7,612 for invocations and separately processed schedules. Both returned 688 rows exposing 13,280 fields. Batch materialized 7,145 tuple fields. Memo materialized 6,842 because it could reuse an answer even after an input change that left all observed values equal.

## Isolating the effect of sharing

`replan` computes the same classes and results as `batch` but rebuilds each alignment and projection. The following counts measure integer positions processed. A joint key contains one ID per distinct varying parent schedule. A projection maps an old class ID to a merged result class.

| Workload | Replan joint cells | Batch joint cells | Replan projection codes | Batch projection codes |
| --- | ---: | ---: | ---: | ---: |
| Invoice | 10,439 | 7,081 | 1,971 | 1,168 |
| Pages | 6,344 | 5,928 | 2,340 | 2,132 |
| Exposure | 5,963 | 4,757 | 2,345 | 1,742 |
| Cabinets | 0 | 0 | 0 | 0 |
| Total | 22,746 | 17,766 | 6,656 | 5,042 |

Sharing avoided 4,980 joint key cells and 1,614 projection codes. It used 351 alignment probes to build 185 plans and 107 projection probes to build 83 projections. Cabinets needed only single-axis bindings. Its eight schedules each served seven stages, saving repeated binding construction without any multi-axis joins.

## Costs and limits

All modes start cold with the same inputs and graph. `--detail` reports source and request reads, setup edges, equality checks, cache operations and output assembly. A stage visit is one dispatch from the graph. A batch visit can contain many calls. Memo built 661 dependency edges, did 14,092 mask unions and tested 15,447 results for equality. Bit lengths are reported because integer operations grow with graph width.

Batch construction stores one source history record per initial slot and effective field change. Each varying source, uncached multi-axis join and uncached projection builds a vector of length `E`. A vector uses bytes through 256 snapshots and a tuple of integers above that. Interning reads entire candidate vectors, but edges then carry handles. Each stage reads its parent handles to form a set and maps each argument position back to an axis. For a new join of `k` different varying schedules with `k > 1`, grouping constructs `E × k` integer key cells. Retained bindings contain `k + 1` cells per observed combination, including the broadcast slot.

Across the four cold runs, batch held 2,177 value slots, 6,892 binding cells and 14,860 retained code bytes. Memo held 424 current values plus 10,421 key and result slots. These are sums across runs, excluding container overhead, scratch and output. Payload size, hashing, allocation and disposal cost vary. Batch retains its tables until the queue ends. Many unrelated schedules can make storage grow as the number of stages times `E`.

For a stage with `v` dirty visits and `u` distinct argument tuples, batching avoids `v - u` calls. Across stages their cost plus avoided propagation must exceed alignment, labeling, retention and decoding costs. Against full memoization the call saving is zero. The counters establish work reductions only. Elapsed time remains unmeasured.

The optional `auto` mode takes a single request directly. For longer queues it declines grouping if no source revisits an earlier value, after charging history discovery. A constant queue needs one evaluation. Otherwise the fallback runs dirty propagation, reading the queue again. This rule has two instructive failures.

* In `pairs`, the coordinates repeat separately but every pair is new. The rule admits grouping. All methods make 576 calls on 144 requests. Batch retains 600 value slots versus six current slots for dirty propagation.
* In `fold`, distinct source values collapse to four repeating points at the first stage. The rule declines and makes 576 calls. Batch and memo need 156. The `unique` control keeps all values distinct and even unguarded grouping needs 576 calls. In both queues the declined attempt visits 288 patch items across the two passes, versus 144 in direct execution.

No exact evaluator can promise fewer calls on every program. Give a chain of opaque unary stages distinct inputs and let every stage return its argument. Skipping any stage-input pair leaves a second possible program that differs only at that pair and returns a new value there. Its final answer changes on that request. An exact evaluator therefore needs every pair on this example.

The approach draws on dictionary encoding, run-length encoding, partition refinement, memoization, hash-consing and incremental dataflow. The useful combination here is sharing an alignment across unrelated value domains while keeping one answer per queued observation. No novelty claim is made.
