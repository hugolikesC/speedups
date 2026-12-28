# Queue backlog

`cases(seed)["queue-backlog"]` returns `(spec, requests)`. State `q` counts
pending jobs in a queue with capacity `K`. Each symbol supplies arrivals
`a` and service slots `d` per tick. Service can use new arrivals immediately.
Only the jobs left after service compete for queue space.

For `x = q + a - d`, the next state is `p = min(K, max(0, x))`. The tick
cost is `p + 31 * max(0, x - K) + 2 * max(0, -x)`, charging for pending
jobs, dropped jobs and unused slots respectively. The two tables in
`spec = (nexts, costs)` store these values by state and symbol.

| Symbol | Arrivals | Service slots |
|---|---|---|
| 0 | 0 | 0 |
| 1, 2, 3 | 1, 3, 5 | 0, 1, 2 |
| 4 | 6–13 | 0 |
| 5, 6, 7 | 0, 1, 2 | 1, 3, 5 |
| 8 | 0 | 5–12 |

The seed fixes the capacity (60–91), burst and extra service sizes, and
request shapes. Each request starts afresh and cycles through growth,
a burst, draining, extra service and an idle period. One phase per cycle
lasts an extra 384–1407 ticks. Idle periods preserve the backlog and
continue charging for it.

`special(spec).apply((start, runs))` processes each `(symbol, count)` in
order and returns `(final_backlog, total_cost)`. For example, starting at
two jobs, two arrivals at one per tick leave three then four jobs. Two idle
ticks each cost four, then one service tick leaves three.

```python
from workload import cases, special

spec, _ = cases(1)["queue-backlog"]
assert special(spec).apply((2, ((1, 2), (0, 2), (5, 1)))) == (3, 18)
```

## Specialist

For each symbol, the fixed drift `h = a - d` can be recovered as
`nexts[0][b] + nexts[K][b] - K` because its magnitude is at most `K`.
A nonzero drift reaches a fixed endpoint at zero or capacity. Starting
there and working outward, the engine stores the ticks to that endpoint
and the sum of charges in excess of its per-tick rate. Each entry adds
one tick and its charge minus the rate to the successor's entry. This
includes any partial overflow or unused service on the crossing tick.

After reaching the endpoint, a run of length `n` costs `n * rate + offset`.
For shorter runs the charges form an arithmetic progression from `q + h`
to `q + n * h`. With zero drift each state is already fixed.

With `S` states and `M` symbols, preparation takes O(SM) time and space.
A request with `R` runs takes O(R) arithmetic operations and O(1) extra
integer variables. Integer sizes grow with counts and totals. This method
requires the queue transitions and costs above.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The check replays both seeds tick by tick and tests boundary crossings,
interleaved engines, retained answers and counts up to `2**63 - 1`.
