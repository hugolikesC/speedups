# Validate the last report after an edit

A survey correction can move a sample without moving the upper boundary. An express service can replace a local connection at the same total travel time. In both cases the last report contains enough information to check whether it still answers the question.

`trial.py` uses Python 3.10+ and the standard library. Each function starts cold and returns an immutable tuple of complete reports, one initial answer followed by one per batch. The input is `(operation, initial_rows, batches)` with operation `profile`, `travel`, `wrap` or `rank`. Each batch contains ordered `(index, replacement)` pairs for a fixed-length sequence. Valid negative indices and repeated writes follow Python list semantics. Only the final state of each batch is visible. Answers are values, so sharing an unchanged tuple is allowed.

```python
from trial import direct, strong, optimized

job = ("profile", (10, 3, 10), (((1, 10),), ((1, 11),)))
reports = optimized(job)
assert reports == direct(job) == strong(job)
assert reports[0] == reports[1] == ((0, 10), (2, 10))
assert reports[2] == ((0, 10), (1, 11), (2, 10))
```

The first correction reaches the chord. The middle sample is still redundant. The next correction creates a new vertex.

## One update rule

`direct` solves from scratch after every batch. `optimized` starts with the same solver and writes the whole batch into a private list. It checks the conditions touched by each edited row against the old answer and the **final** data. Untouched conditions retain their truth. If all checks pass, keep the answer. Otherwise pass just the failed checks to a local repair if available, or stop checking and solve afresh. Repair reads the complete updated list.

The check budget is `max(1, min(8, n // 8))` edited records for `n` rows. Larger batches go straight to the solver. This common heuristic limits even linear position searches to eight per batch. There is no training pass, saved state between jobs or lookahead. Adding an operation requires a proof of its checks and any repair.

## Reports and controls

- **Clearance profile** returns the vertices of the upper concave envelope of integer heights at consecutive positions. The full solver pops nonconcave and collinear middle points. Binary search locates each edit. Old vertices must retain their height and every other sample must stay on or below its chord. Repair keeps old vertices at their updated heights and adds failed samples. A falling vertex can expose points under either adjacent chord, so include those spans too. Every omitted sample remains below a chord with both endpoints unchanged or raised. A conservative size check falls back to a full scan for large exposed spans. `strong` maintains separate hulls of 16-sample blocks and merges them when a block hull changes.
- **Travel** returns minimum times to stop zero on a nonempty ring. Each row gives nonnegative integer times to offsets −1, +1 and −3. Reverse Dijkstra supplies the initial distances. For each edited origin except zero, its old distance must equal the minimum of cost plus successor distance. These equations bound every path from below. Require a minimizing step to a strictly lower label or the depot. Follow old shortest paths on untouched stretches and take such a step at each edit. Labels never increase and strictly decrease between edited origins, so an equal-cost path reaches zero. This avoids accepting a stale zero-cost cycle and can reject a safe zero-cost detour. `strong` saves an actual shortest-path tree, checking that each chosen cost is unchanged and no edge improves a label. The fixture includes express substitutions at equal total time.
- **Wrapping** returns exclusive greedy line ends for integer word widths 1–72 with one separating space and 72 columns. Every line must fit and exclude its next word. Check the containing line and, for a first word, the preceding line. At most 36 words fit per line. These conditions uniquely force the breaks. Both repair and `strong` restart near the first suspect word and stop at an old boundary strictly after the last suspect. The remaining lines then have valid old breaks. The control treats every edit as suspect. Distant edits can make it scan a long span.
- **Dispatch** returns job indices sorted by integer priority, then original index. Test both neighbors of each edited job in the previous permutation. This covers every possibly broken adjacency. Finding the position by tuple search costs up to `n` comparisons per check. `strong` sorts the previous order with updated unique keys `n * priority + index`. Frequent reorderings exercise failed checks and dense fallback.

All methods pay for initial setup, edits and result construction. Reuse saves computation only when avoided work exceeds checks and repair. The retained history can still require one full tuple per revision. A changed report can cost a check plus a full solve. Profile repair sorts its candidate points. Reflow can reach the end of the paragraph. A harmless dense batch loses the opportunity to reuse the answer.

## Verification

```sh
python3 -B check.py
python3 -B -c 'import trial as t; print(t.optimized(t.cases(1)["third"])[-1])'
```

The checks compare independent reference algorithms, finite pairs of small inputs, online prefixes, aliases and histories generated with seeds 1 and 2. Each supplied job contains 20 batches. The reported reuse counts refer to consecutive replies sharing the same tuple. They do not measure elapsed time.
