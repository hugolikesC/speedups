# Reuse threshold decisions while rows and branches change

A dashboard asks whether enough warehouses can fill an order. Every refresh replaces some stock records and the required count can move. Refreshing *all* affected scores is optional. Store bounds on the total, then refresh just enough missing scores in the original row order. The order gives a second guarantee beyond ordinary caching.

## Contract

`Certified(rows, score, B).apply(edits, k)` returns the exact Boolean
`sum(score(row) for row in current_rows) >= k` after applying the ordered batch of `(index, replacement)` pairs. Use a fixed number N of immutable rows, a sized batch, valid indices, integer k and pure, total, independent integer scores in [0, B]. Later edits of the same position win. Every call returns one result before the next batch. No future requests are required.

Rows can change arbitrarily, including which branches the scorer takes. A changed shared dependency must invalidate every affected row. This method assumes that skipped calls, intermediate results and the route taken through a branch are unobservable. An exact sum, explanation of all matches or callbacks with side effects need a different contract.

```python
from experiment import Certified, fillable

gate = Certified(((3, 1, 3, 2, 1), (0, 1, 4, 2, 3)), fillable, 1)
assert gate.apply((), 1)
assert not gate.apply(((0, (1, 1, 3, 2, 1)),), 1)
```

## Certificate and work bound

Keep L, the sum of still-valid scores, and H = L + B times the number of unknown rows. Initially [L,H] is [0,NB]. Invalidating a known score v subtracts v from L and adds B−v to H. Editing an unknown position has no effect on the interval. Evaluating a missing score reverses those updates with the new value. Each known contribution is exact and every other contribution lies in [0,B]. Thus L ≥ k proves true and H < k proves false, including equality at the lower edge. Otherwise evaluate the lowest unknown index and repeat. Each evaluation removes one unknown, so the procedure terminates.

A prefix holds the scores reached so far, with holes for invalidations. The unused suffix needs no score storage. Sparse edits put newly created holes in a min-heap. When twice the batch length reaches the prefix length and at least one score was invalidated, rebuild the hole order by scanning the prefix backwards into a stack. Take the smaller of the heap minimum and the stack's last item before extending the prefix. This avoids a heap operation per row on a full refresh. The rebuild only changes the ordering data, preserving all untouched scores.

Let D be the number of scorer calls by a fresh left-to-right scan with the same stopping rule, V the sum of distinct edited positions **within** each batch, and C the number of scorer calls made by the certificate.

1. **Per answer, C ≤ D.** Before scoring index i, the certificate knows every earlier row. Its interval is a subset of the interval a fresh scan has after that prefix. If the narrower interval is still undecided, so is the wider one. The direct scan must visit i too. This also bounds scorer work for rows of unequal costs.
2. **Over the stream, C ≤ N + V.** Each row version can be evaluated at most once. Only replacing that row can invalidate its score. Multiple edits to an already unknown row create no extra obligation. Together these bounds give total C ≤ min(total D, N + V), even for adversarial edits and thresholds.

For Q requests and U edit records, the rebuilds examine at most 2U prefix slots in total. There are at most U heap insertions and no more removals. With unit-cost integer arithmetic, work outside scoring is O(N + Q + U + C + (pushes + pops) log(N+1)). The N term copies row references. With maximum prefix length F, extra live storage beyond the rows is at most 2F logical list entries plus constant state. Python allocation slack and object sizes are excluded.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` here on Python 3.10+. Each stream is checked answer by answer against a full sum. Direct short-circuits in source order. Eager stores an exact total and updates each replacement immediately. The certificate starts with zero scorer calls. Test-oracle work and input generation are excluded for all methods.

Each of the five streams has 128 rows, 64 answers and 32 true answers. The first three replace eight rows per refresh after the first question. Their targets change every eight questions. Layout counts greedy wrapped lines per paragraph. Inventory tests kit availability per warehouse. Exposure counts clipped pixels per tile after a gain change.

The certificate answered **21 of 64** layout questions, **26 of 64** inventory questions and **20 of 64** exposure questions without scoring a single row. All of these questions included edits. Both adverse streams required scoring on every question.

| Stream | Edits | Direct scores | Eager setup + edits | Certified scores | Threshold comparisons direct / eager / certified | Invalidations | Heap pushes / pops | Prefix slots scanned on rebuild | Peak extra entries |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Layout | 504 | 4,706 | 128 + 504 | 456 | 9,508 / 64 / 1,008 | 359 | 359 / 358 | 0 | 152 |
| Inventory | 504 | 3,375 | 128 + 504 | 311 | 6,846 / 64 / 718 | 273 | 273 / 237 | 0 | 116 |
| Exposure | 504 | 4,097 | 128 + 504 | 392 | 8,290 / 64 / 880 | 309 | 309 / 307 | 0 | 129 |
| One pivot | 63 | 8,192 | 128 + 63 | 191 | 16,480 / 64 / 478 | 63 | 63 / 63 | 0 | 129 |
| Dense | 8,064 | 8,192 | 128 + 8,064 | 8,192 | 16,480 / 64 / 16,480 | 8,064 | 0 / 0 | 8,064 | 256 |

Direct and Certified each copy N row references and write U replacements. Eager only needs N scores and U score replacements. Certified checks the prefix boundary on each edit, reads a score slot on each in-prefix edit and writes a slot per invalidation and evaluation. Each such event updates both endpoints. The program also prints those edit reads, stack insertions and removals, and comparisons between the two queue heads. Dense made 8,064 stack insertions and 8,064 removals. Heap operations are counted as individual operations with logarithmic worst-case cost, without assuming a particular number of machine instructions.

## Failure cases and selection

- **Spent slack.** Three unit contributions meet threshold 3. Lower the threshold to 2 and zero one row, then zero a second row. Reusing the original total minus just this batch's possible loss says true twice. The second answer is false. Keeping all unresolved losses in the interval fixes this.
- **Order matters.** On (1, 0, …, 0) of length 128, threshold 2 first forces a full scan. Replace the first 127 records in order with new records scoring the same and ask for threshold 1. A last-in-first-out worklist evaluates 127 rows. The ordered certificate and direct scan each evaluate one. Conversely, 128 edits of just one row must not flush 127 unrelated scores. Both attacks are replayed by `check.py`.
- **No savings near a decisive boundary.** With 63 positives among the first 127 rows and threshold 64, the last row decides. Replacing only that row each time ties Eager on score count with more bookkeeping. Replacing every row also ties Direct and makes reuse overhead a loss. The dense scan avoids heap churn but cannot skip a necessary evaluation.

Choose Direct for one-off cheap predicates or repeated full replacements. Use Eager for inexpensive scores close to the threshold with sparse changes. The certificate is attractive when avoided evaluations pay for maintenance. For example, inventory avoids 321 scorer calls relative to Eager while adding 654 threshold comparisons, 510 heap operations, and different storage and update costs. With uniform scorer cost s and respective non-scoring costs M, the break-even condition against Eager is 321s > M_certified − M_eager. Unequal costs require summing the actual avoided work. These are work counts with no elapsed-time claim.

This combines familiar short-circuit evaluation, interval bounds, incremental view maintenance, dirty flags and demand-driven recomputation. The useful combination here is preserving the original evaluation order while retaining bounds across edits, so both callback guarantees hold at once. No novelty claim.
