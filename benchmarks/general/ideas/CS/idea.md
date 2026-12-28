# Reorder a conjunction from its first failures

Use `adaptive(checks, rows)` in place of `direct(checks, rows)` in
`experiment.py`. Both take finite, stable sequences and return one Boolean
per input row in order, preserving duplicates. No selectivity estimates,
cost hints or training data are required. An empty conjunction passes.

**Contract.** Every check must return a Boolean, be pure and deterministic,
and run independently on every row. Outcomes may be arbitrarily correlated. The
observable result is the conjunction. Keep the direct version if a check
provides a prerequisite, the first error matters, effects or exceptions
are observable, or individual costs vary widely. Reordering preserves the
mask because each row passes exactly when all its checks pass.

## Learn while producing results

Start each 512-row block in the original order. On the first 32 rows,
count only the first failing slot per row. Keep the answers. No skipped
check is probed and no row is replayed. Sweep the slots once from right
to left. Swap adjacent slots if the right slot has strictly more first
failures. Add the difference in counts to a running credit on each swap.

Use the new order on the rest of this block only if credit reaches 32,
a conservative pilot saving of one call per row on average. Skip the sweep
when every pilot row passes or fails immediately. Use direct execution for
fewer than two or more than 512 checks and for blocks shorter than 128 rows.
These cutoffs are heuristics. Each block starts afresh to limit stale plans.

Suppose 50 rows fail checks 1–11 together,
40 fail only check 12 and 10 pass. Ranking by marginal rejection rates
leaves 650 calls. The sweep puts 12 second, requiring 250 calls on those
rows. The ten redundant checks had no first failures.

## Guarantee and optimality

Number slots from 1 to m. If a row originally failed first at slot i,
it must fail by the new position p(i) of that slot. A backwards sweep can
delay any slot by at most one because it never revisits the position to
which it moved a slot right. Therefore **every future row costs at most
one additional callback**, even under arbitrary drift. A passing row costs
exactly m. A row failing only slot i shows why p(i) ≤ i+1 is necessary
for this guarantee over arbitrary truth vectors.

Let h(i) count pilot rows stopped at i and P count passes. For any
permutation an upper bound on replay calls is

    P m + sum over i of h(i) p(i).

This is tight given only the observed prefixes and unrestricted unseen
outcomes. Set each unseen suffix to all true. Additional known logical
relations could tighten it. The bound equals actual calls for the original
order. Each swap lowers it by the count difference, so credit is a lower
bound on calls saved **on the pilot**. It does not predict future savings
without a distribution assumption.

The sweep minimizes this bound among permutations satisfying p(i) ≤ i+1.
Fill position r from the right. Slots with i ≥ r−1 still unplaced are
eligible. Put the smallest eligible count there. In any optimum, exchanging
that slot with the occupant of r preserves feasibility and cannot increase
the sum. Repeat. For r ≥ 2 exactly two slots are eligible, the surviving
slot from the right and original slot r−1. This is the single adjacent
sweep. The optional threshold may decline its optimum.

## Work and limits

For each sampled block, initialize m counters and index each pilot call
with `enumerate`. Make 32 counter updates including passes. A sweep copies
m references, compares m−1 pairs and makes at most m−1 swaps. The rest
uses the direct inner loop. Each block uses two bounded iterators and
one plan decision. Auxiliary storage is O(m) plus the O(n) result.
The optional demonstration audit retains one histogram per sampled block.
No persistent cache is maintained.

For similar callback costs c, break-even requires actual avoided calls
times c to exceed the extra indexing, counter, iterator and planning costs.
If the remaining rows match the pilot's original-order first-failure
frequencies, a block of b rows offers at least
(b−32) × credit / 32 avoided calls after sampling. With cheap inlined
tests even substantial call reductions may lose elapsed time.

### Reproduce with Python 3.10+

Run `python3 -B experiment.py` and `python3 -B check.py` here. Each synthetic
case below uses 4,096 rows, eight pilots and identical full output masks.
Calls include pilots. Indexed counts pilot calls. Used counts adopted
plans. Diagnostic wrappers count invocations separately for each method.

| Case | Slots | True | Direct calls | Adaptive calls | Indexed | Sweeps | Swaps | Used |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shared calendar conflicts | 12 | 241 | 24,599 | 11,291 | 1,548 | 8 | 81 | 8 |
| Moving point cloud, convex clipping | 12 | 874 | 31,474 | 22,855 | 2,093 | 8 | 53 | 7 |
| Verbatim text export | 16 | 647 | 57,022 | 31,312 | 3,600 | 8 | 120 | 8 |
| All pass | 16 | 4,096 | 65,536 | 65,536 | 4,096 | 0 | 0 | 0 |
| Phase reversal | 16 | 0 | 7,936 | 11,776 | 4,096 | 8 | 120 | 8 |
| Unequal costs | 16 | 0 | 50,176 | 7,936 | 3,136 | 8 | 120 | 8 |

Phase reversal makes every post-pilot row pay the extra call. In the
unequal-cost case the last check examines 100 cells every time. Moving
it forward raises actual cell comparisons from 354,304 to 407,104.
Another blind spot is a universal rejector hidden behind earlier failures.
The five-slot test in `check.py` gives it no credit despite its potential
to reduce 1,280 calls to 512.

The checks enumerate small feasible orders, truth vectors and replay
samples, then exercise boundary sizes, ties and declined plans.

## Related techniques

This draws on database predicate ordering, short-circuit profiling,
self-organizing lists and adjacent exchange arguments in scheduling.
The combination here uses censored first-failure counts and a per-row
displacement limit. No claim of novelty or elapsed-time improvement.
