# Predicting the next short-circuit check

A job is `(kind, rules, rows)`. Each function returns one Boolean per row in
input order. True means that every check passed. Rows arrive sequentially.
The tests must be pure, total and independent of execution order. Their
outcomes may be correlated. Callers needing the first failure, diagnostics
or side effects cannot use this shortcut.

| Kind | Rule and row | A check fails when |
|---|---|---|
| `notes` | Literal ASCII phrase, ASCII report | The report contains the phrase |
| `clip` | Integer half-plane (a, b, c), point (x, y) | ax + by > c |
| `calendar` | Occupied time mask, tuple of requested masks | Occupied and requested bits overlap at the same station |

Time masks are nonnegative integers. A calendar row has one mask per rule.
The empty rule list accepts every row. For example, a reservation may use
slot 1 at the first station, but slot 0 there is occupied.

```python
from trial import direct, strong, optimized

job = ("calendar", (1, 4), ((2, 2), (1, 0), (0, 4), (0, 0)))
assert direct(job) == strong(job) == optimized(job) == (True, False, False, True)
```

## Three online policies

All policies use the same application loop. Direct scans in input order.
Strong moves each newly observed blocker to the front once. Previously
useful checks stay ahead of unobserved ones, with no further movement for
repeat hits.

Optimized learns a table mapping the previous blocker to its last observed
successor. A correct prediction during an ordinary scan enables probing.
With enough credit, try the predicted check first unless it already comes
first. A failure proves rejection immediately. Otherwise remove that index
temporarily, scan the remaining checks in order and restore the index.
No test runs twice on one row.

On a surprise, follow the expected transition tentatively for one row.
If the next prediction works, discard the anomaly. Otherwise learn from
the observed outcomes and disable probes until another ordinary scan
confirms a prediction. This lets an isolated clean row interrupt a cycle
without erasing it. Only the order of real checks is predicted.

## Work and limits

A successful probe costs one test. A passing probe incurs one extra test
exactly when an earlier check fails. Only allow a probe with 64 credits,
spend them on that extra test and replenish up to 64 by the known direct
test count after a scan. Start empty and earn nothing on successful probes.
Consequently every prefix incurs at most floor(total direct tests / 64)
positive excess tests, even before counting savings.

For n rules and m rows, setup and auxiliary space are O(n) plus O(m) output.
All policies can test all n rules on each row. Strong spends O(n) per new
blocker. Optimized uses constant state per blocker, constant work to look up
a prediction, and up to O(n) reference shifts on a passing probe. The test
bound excludes list movement, dispatch and variation in individual test
costs. An expensive misplaced probe can dominate the job.

The synthetic examples favor recurring failures. Exporters rotate through
common editorial warnings, a rotary path repeatedly crosses clipping
planes, and scheduled production waves encounter staggered maintenance.
Unrelated reservations use the same mask checks with independently chosen
time windows. Unpredictable order, many clean rows or very cheap checks
can leave little work to save. Application-specific indexes can also
change the tradeoff.

Run `python3 -B check.py` here on CPython 3.10+. It compares full replies to
independent definitions and checks the probe bound, including short exhaustive
streams, abrupt changes and randomized jobs. To get the four example inputs,
call `trial.cases(1)` or `trial.cases(2)` and pass each value to any policy.
