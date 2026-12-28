# Wake a pipeline only when an observed decision can change

A title 600 pixels wide with 12 pixels of padding takes two lines at every card width from 312 through 611. Moving the width from 350 to 351 can leave thousands of such decisions intact. Give each title two possible wake-up points. When the smallest live upper limit holds after a resize to a wider card, every other upper limit holds too.

## Contract

`Pipeline(initial, stages, mode="indexed")` numbers the integer sources first, then the stages in a fixed topological order. A stage is a total, deterministic function of immutable constants and observations of earlier channels. It returns a plain integer. Every dependency, including branch selectors, must go through the reader. Values must be interchangeable by integer equality. No hidden state, side effects, saved readers or observation of call counts.

- `r.get(i)` returns the current integer. Only that value preserves this observation.
- `r.ge(i, k)` returns a boolean. The observed half-line is either x ≥ k or x ≤ k − 1.
- `r.bucket(i, width, origin=0)` returns the floor of (x − origin) / width. For answer q the interval is [origin + q × width, origin + (q+1) × width − 1]. Widths are positive integers. All parameters are integers.

`apply(edits, requests)` takes a dictionary of source replacements and an ordered sequence of channel IDs. All edits take effect together. It returns a tuple in request order, preserving duplicates and any older answers. An empty request still updates every affected stage. Construction evaluates all stages once. This contract assumes an exact change stream. Discovering edits by comparing full snapshots would add a separate scan.

```python
from experiment import Pipeline

def wrap(r):
    width = r.get(1)
    if r.ge(0, width + 12):
        return 1
    return 2 if r.ge(0, (width + 1) // 2 + 12) else 3

page = Pipeline((350, 600), (wrap, lambda r: 44 + 18 * r.get(2)))
assert page.apply({0: 351}, (3, 2, 3)) == (80, 2, 80)
assert page.apply({0: 311}, (3, 2, 3)) == (98, 3, 98)
```

## Why skipping is exact

Intersect all observations of each parent during a call. If the current parent values lie in those intervals, the first observation repeats. Determinism then forces the same next observation, including any computed threshold. Induction gives the same branch, read set and answer. Inputs outside that executed path can change freely.

Each channel stores its exact readers separately. Interval readers share two heaps, keyed by upper limits and negated lower limits. A channel starts without heaps and builds them on the second interval subscription. Before a change all live intervals contain the old value. An increase can exit only through an upper limit. Pop smaller limits, validate them against the current subscription, and stop at the first surviving bound. Decreases use the other heap. No old read set is traversed for a stage that stays asleep.

Enqueue affected stages once in increasing ID order. All their possible parents have settled by the time they run, even if a new branch reads a previously unused parent. Refresh subscriptions on every actual call. Only a changed answer wakes downstream consumers. For example, switching from A = 5 to B = 5 must still replace the subscription to A, or a later edit to B could be missed.

Obsolete heap entries are discarded when encountered. An old entry matching a reinstalled bound can give a valid duplicate offer, which the queue suppresses. Rebuild both heaps when their combined length exceeds four times the current interval readers plus eight, and release them on empty. Only current subscriptions and a bounded number of obsolete endpoints are retained.

## Reproduce

Run `python3 -B -bb experiment.py` for the counter ledger and `python3 -B -bb check.py` for fused direct controls, randomized graphs, edge and heap invariants, silent branch changes, reconverging batches and recovery after dense updates. Both use Python 3.10+ and the standard library. No clocks are used.

Each synthetic trace has 96 batches after setup. Layout wraps 144 titles under a three-line cap, takes row maxima and propagates vertical positions through 48 rows. Cartons rounds 144 shortages to case capacities and supplier lots, then pools shipment volumes on 12 routes. Captions advances through all 144 timed cues with a backward seek, selecting the highest-priority active label per lane. Respectively 101 of 13,920, 104 of 13,920 and 106 of 41,568 source positions change across those batches.

`direct` runs every stage on a changed batch. `readers` tracks only actually read channels and stops on equal outputs. `test` checks intervals by walking the readers of a changed channel. `indexed` finds the same affected stages via the heaps. Every mode returns identical ordered answers, verified on every batch.

| Updates only | Direct calls | Readers calls | Test and indexed calls | Test visits | Indexed visits | Returned integers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Layout | 36,864 | 14,174 | 412 | 14,183 | 513 | 18,432 |
| Cartons | 43,872 | 15,609 | 1,893 | 15,685 | 2,684 | 15,072 |
| Captions | 16,128 | 14,228 | 808 | 14,257 | 984 | 1,152 |
| Cartons, repeated shocks | 43,872 | 43,872 | 43,872 | 57,600 | 58,901 | 15,072 |
| Cartons, two early shocks | 43,872 | 17,032 | 3,678 | 17,458 | 5,114 | 15,072 |

On the three sparse traces, testing intervals saved calls and indexing them saved visits. A visit counts one exact reader, one linearly tested interval or one inspected heap root, including a stopping root. A pop also needs a membership check. Heap operations and visits have different costs. The independent direct loops in `check.py` fuse the arithmetic and need 13,824 card or SKU visits per update stream. The caption loop stops at the first active cue in each lane and inspects 8,078 cues. These loops pay no callback or index overhead. None of the counts establishes an elapsed-time speedup.

## Setup, maintenance and limits

| Indexed workload | Setup calls / reads | Setup edges / heap entries | Update reads | Old and new edge checks | Adds / drops | Endpoint pushes / pops | Final edges / heap entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Layout | 384 / 793 | 671 / 196 | 869 | 1,648 | 62 / 62 | 104 / 58 | 671 / 242 |
| Cartons | 457 / 826 | 744 / 226 | 7,265 | 13,112 | 947 / 947 | 1,434 / 727 | 744 / 234 |
| Captions | 168 / 456 | 452 / 148 | 3,395 | 6,050 | 972 / 936 | 574 / 455 | 488 / 267 |

All modes pay the setup calls and reads. Including setup, indexed versus direct calls total 796 of 37,248 for layout, 2,350 of 44,329 for cartons and 976 of 16,296 for captions. The indexed carton trace also had two update-time heap rebuilds, checking 572 directional bounds and installing 465 entries. The other two ordinary traces needed none after setup. The ledger separates comparisons, intersections, queue offers, accepted jobs, stale pops, heapification and released state. Each accepted job entails one scheduling heap push and pop. The stage_changes and output_checks columns count incremental comparisons and their outcomes only. Direct passes and adaptive rebuilds overwrite all results without equality tests. Output materialization is linear in the requested length regardless of reuse.

With bounded integer costs and ordinary hash-table behavior, an exact reader costs one visit. A change examines each popped endpoint plus at most one stopping root in its direction. Even a change that wakes nobody can pop stale entries. A changed interval costs up to two logarithmic insertions, and each expired entry one logarithmic pop. Rebuilding is linear in the resident list sizes. A scheduled stage pays its body, the old and new edge scans and logarithmic queue operations. Setup allocates per-channel containers and installs all live edges. Logical storage is linear in channels and live edges, including bounded stale entries. Actual Python containers may retain spare capacity. The accounting counters also cost work.

For layout the index avoided 13,670 reader visits against `test`. Across setup and updates it required 297 explicit endpoint pushes, 58 pops and three heapified entries. Break-even requires the saved scanning cost to exceed this extra work and the cost of holding the index. A one-shot job cannot amortize it.

The repeated shock case alternates one shared target between 800 and 1,600. Every stage changes. The indexed mode makes all 43,872 calls plus 42,678 endpoint pushes and pops. Direct execution avoids that maintenance. With `adaptive`, two successive changed batches running at least three quarters of the graph discard tracking. The next four changed batches run directly, rebuilding from current values on the fourth. Repeated dense probes double that interval up to 64. A sparse probe resets it. This cuts shock-case visits to 6,005 while paying for four full index rebuilds and five releases. In the early-shock case the policy overreacts and runs 5,401 calls against 3,678 for continuous indexing. It has no access to future changes.

This draws on familiar dynamic dependency tracking in reactive systems, unchanged-output cutoffs in build systems, and priority queues for event scheduling. The experiment evaluates their combination for integer observations. It makes no novelty claim.
