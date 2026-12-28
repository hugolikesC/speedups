# Batch schedules

`cases(seed)["batch-schedules"]` returns a tuple of spare worker counts and a
list of 74 requests. Each 12-hour shift has 48 quarter-hour slots. A fixed
pool of 96 workers faces 0 to 112 reservations per slot, so negative counts
indicate overbooking. The same plan repeats for 42 to 63 days.

An empty batch and a boundary check precede 72 batches of 30 to 48 jobs plus
one cancellation each. Jobs start on shift boundaries and last 1 to 28
shifts. Each request is a tuple of half-open slot ranges. Replies preserve
order and duplicates, giving the minimum spare count and its first absolute
index, or `(None, None)` for an empty range.

`special(spec)` assumes exact repetitions of one complete 48-slot plan.
It stores the first minimum of each shift as an immutable pair. If the
range contains that pair's index in the starting shift, the answer is
already known. No earlier slot in the shift ties it, and no later shift
can beat it. Otherwise a scan of at most the first 48 slots suffices,
since 48 consecutive slots cover every phase. This also handles ranges
that start or end between shift boundaries.

For N slots and period P = 48, construction takes O(P + N/P) time and
extra space. For Q ranges, aligned requests take O(Q) time and arbitrary
requests take O(QP) time in the worst case. Each call uses O(Q + P)
temporary space including the output. The engine retains its input and
keeps no request history.

```python
from workload import special

plan = (5, 2, 2) + (6,) * 45
engine = special(plan * 2)
assert engine.apply(((0, 96), (2, 52), (48, 96), (96, 96))) == (
    (2, 1), (2, 2), (2, 49), (None, None)
)
```

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The check compares both seeded workloads and off-grid ranges against a
direct scan and rechecks saved replies after releasing both engines.
