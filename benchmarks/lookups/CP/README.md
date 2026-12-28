# Machine status

`workload.cases(seed)["machine-status"]` returns a tuple of one-second machine
readings and a list of 86 requests. Each reading is 0 (stopped), 1 (degraded)
or 2 (running). A trace spans 180–240 minutes. Each cycle runs for 30–150
seconds, degrades for 3–24 seconds and has a one-in-four chance of stopping
for 2–30 seconds. The trace ends at the requested duration.

An empty request and a batch of boundary and duplicate queries precede 84
batches of 16–48 short windows. A short window is a single reading with
probability one quarter, otherwise a draw from 1–16 seconds. Every seventh
batch also searches at least 95% of the trace, trimming less than 2.5% from
each end. All draws use a local `Random(seed).random()` stream.

For each half-open interval `[left, right)`, `apply` returns the lowest code
and its first index in the original trace. Empty intervals yield
`(None, None)`. Results retain the request's order and duplicates.

```python
from workload import special

engine = special((2, 1, 2, 0, 0, 1, 2))
assert engine.apply(((0, 3), (1, 6), (4, 6), (2, 2))) == (
    (1, 1), (0, 3), (0, 4), (None, None)
)
```

The specialist packs the codes into bytes and makes a second copy with every
1 changed to 0. For windows longer than one reading, the first zero in that
copy locates the first issue. If none exists, the leftmost reading wins. A
stop there wins immediately. For a degradation, only a stop in the remaining
suffix can win, so a second search in the original bytes finds the first one.

Construction takes O(N) time and space. For Q intervals of combined length L,
queries take O(Q + L) worst-case time, O(Q) result space and constant additional
space. The engine accepts only the three codes above. Repeated long all-running
windows each require a full scan.

Run `python3 -B check.py` from this directory with Python 3.10 or later. The
checks compare both seeds, all three-code traces through length six and
interleaved long traces against a direct scan.
