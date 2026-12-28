# Sparse latency floors

`workload.cases(seed)["sparse-latency-floors"]` returns a tuple of processing
times and a list of polling batches. Each trace has 14,336–16,384 jobs.
Single-tick calibration jobs bookend the trace. Interior jobs take 1–10 ticks
in normal operation and 8–31 during one sustained overload. All choices use
a local `random.Random(seed)` and its `random()` stream.

One poll in every six carries a report, leaving 80 of 96 batches empty.
The first report covers the entire trace, the overload and an empty window
at the end. Each later report covers at least half the trace rounded down
and may add a spot check of up to 64 jobs.

For each zero-based half-open window `[left, right)`, the answer is the least
duration and its first index in the original trace. Empty windows return
`(None, None)`. Replies preserve order and duplicates.

```python
from workload import special

engine = special((1, 9, 4, 4, 7, 1))
assert engine.apply(((1, 5), (2, 6), (3, 3), (1, 5))) == (
    (4, 2), (1, 5), (None, None), (4, 2)
)
assert engine.apply(()) == ()
```

The specialist requires **every duration to be at least one tick**.
It retains the immutable tuple without preprocessing. For each nonempty
window, bounded `tuple.index` finds the first one-tick job. A hit proves
optimality. On a miss, the engine takes the minimum of the window slice
and searches the original tuple within the same bounds for its first match.

Construction and retained auxiliary space are O(1). Empty batches take
O(1) time. A hit costs time proportional to the prefix through that hit.
A miss on a window of length k costs O(k) time and O(k) temporary space
for the slice. A batch of m windows needs O(m) result space. Repeated
windows are searched again.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The check compares both seeds, toy cases and additional queries against
a scan of (duration, index) pairs, including interleaved engines and saved
replies after engine deletion.
