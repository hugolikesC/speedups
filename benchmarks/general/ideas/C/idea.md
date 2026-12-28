# Jump through a recurring schedule while totals keep changing

A script can process 3,653 days of stock movements with seven calls to its daily rule. The weekday repeats. The stock level and accumulated cost keep changing. Store one visit to each weekday, then translate the contribution of a week to each later starting balance. The same calculation handles a pen drawing a repeating border and a batch scheduler summing weighted completion times.

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+ and the standard library.

```python
from experiment import jump, stock

state, output = jump(stock, (0, 120, 0, 0), 3653)
assert state == (6, 3781, 3653, 7235061) and output == b""
```

## Contract

`direct(step, state, count)` and `jump(step, state, count, *, budget=64, report=None)` return a final state and the complete ordered output as bytes. The caller already knows the nonnegative integer number of repetitions of one action. An explicit list of differing actions would require its own discovery pass.

Given state `(q, x, y, z)`, call `step(q)` to obtain `(next_q, d, w, a, piece)`. Append the bytes in `piece` and set the state to

```
(next_q, x + d, y + w, z + x*w + a)
```

Use exact signed integers for all arithmetic. The score uses the incoming position `x`. For a charge on the new position, include `d*w` in `a`. The control `q` must determine the complete action by value, including all output. A callback cannot consult the running totals, time, object identity or hidden state. Mutations, required per-step side effects and rounded arithmetic fall outside the shortcut. The result must fit in memory. An optional `report` dictionary is cleared and filled with discovery and output counts. Missing fields denote zero.

## Discovery on the first call

Counts below eight and nonpositive integer budgets go straight to the plain loop. Only exact built-in integer, string or bytes controls qualify for lookup. A change of type stops discovery. This matters because Python can treat `1` and `True` as the same key even when a rule distinguishes them.

Keep the first index for each control and a list of the preceding states and output lengths. Spend at most `L = min(budget, count // 2)` actual transitions on discovery. Every transition contributes to the answer. On a miss, discard the table and continue the plain loop from the current state. Nothing persists between calls.

Suppose control after `i` actions equals control after `j < i`. By determinism all increments and output pieces repeat with period `p = i - j`. Define

```
D = x[i] - x[j]          W = y[i] - y[j]          S = z[i] - z[j]
k, r = divmod(count - j, p)
h = j + r
```

Copy number `t`, starting with zero, begins `t*D` farther along and adds `S + t*D*W` to the score. The final partial copy starts with shift `k*D`. The saved state at `h` already includes both the prefix and the original partial copy. The exact final state is

```
q[h]
x[h] + k*D
y[h] + k*W
z[h] + k*S + D*W*k*(k-1)//2 + k*D*(y[h] - y[j])
```

This uses exactly `i` calls including the discovery cost, even with a partial final period. Simply multiplying the first score difference fails when both position and weight drift.

## Ordered output

Return the prefix, `k` copies of the period and the saved partial period. A silent period requires no expansion. A result consisting solely of whole tiles uses bytes repetition. Otherwise, if the period emits `P` bytes, reuse a single block holding `ceil(k/8)` periods. Eight blocks cover all complete periods. The tail can contribute up to another `P` bytes, even when some actions are silent. One join needs at most ten parts including the prefix. A one-period block can directly reference the discovery buffer.

## Reproducible work counts

Each row runs once from scratch per method. External counters observe actual callback calls. The plain loop and jump must agree on every final field and byte. Each lookup is one dictionary operation and includes a control type check. Insertions and saved five-field tuples are shown separately.

| Case | Calls direct → jump | Lookups | Entries / tuples | Result bytes | Payload writes direct → jump | Join parts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | 3,653 → 7 | 8 | 7 / 7 | 0 | 0 → 0 | 0 |
| Border | 4,096 → 4 | 5 | 4 / 4 | 9,216 | 18,432 → 9,234 | 0 |
| Dispatch | 1,003 → 6 | 7 | 6 / 6 | 1,003 | 2,006 → 1,134 | 10 |
| Tiny | 5 → 5 | 0 | 0 / 0 | 0 | 0 → 0 | 0 |
| Period 65 | 4,096 → 4,096 | 65 | 65 / 64 | 0 | 0 → 0 | 0 |
| Unique | 4,096 → 4,096 | 65 | 65 / 64 | 0 | 0 → 0 | 0 |
| Dense | 129 → 2 | 3 | 2 / 2 | 65,537 | 131,074 → 74,242 | 9 |

* Stock sums closing inventory over a weekly replenishment plan. Weekly stock rises by seven units. A reorder triggered by stock would invalidate the rule.
* Border emits relative drawing commands. Position and weight are horizontal and vertical coordinates. The score integrates `x dy` along axis-aligned segments. The output contains 1,024 complete motifs.
* Dispatch runs one startup job, then five recurring service slots. Position is elapsed time and weight accumulates job priorities. The score sums priority times completion time. The output retains the startup label, 200 cycles and two additional labels.

Logical writes count payload bytes appended during visits, any explicit temporary tile or expanded block, and every final byte. They exclude allocator moves, metadata and copies inside the callback. Large output still takes linear work. Counts establish no wall-clock ratio.

## Costs and limits

Discovery allocates one dictionary and one list, storing at most `L + 1` keys and `L` snapshots. A successful jump adds two history reads, a division with remainder and a fixed number of integer operations. Large keys, collisions and growing integer widths affect costs. Materialization keeps the visited bytes, at most one additional block and the result. No training, table precomputation or cache invalidation is required.

A hit saves at least half the transitions because the search ends by the midpoint. It pays when the avoided loop work exceeds lookup, storage, arithmetic and any additional assembly costs. Even a hit can lose for eight cheap steps. Period 65 misses the default cutoff by one. A monotone control never repeats. Both pay all direct calls plus discovery. Set `budget=0` for known poor candidates. A known schedule may admit a cheaper handwritten formula.

The checks use a separate reverse sum in which each displacement contributes to all later weights. They cover all control maps of up to four states with fixed signed labels, randomized traces, output boundaries, type changes and a silent run longer than a machine word.

This combines standard first-visit cycle detection, prefix differences, arithmetic progressions and repeated-block expansion. Floyd’s and Brent’s cycle finders offer constant-space alternatives when retaining states costs too much. This experiment stores a bounded prefix to avoid any second walk for the tail. No novelty claim is made.
