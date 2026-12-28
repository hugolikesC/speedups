# Strip inspection

Run `python3 -B check.py` from this directory with CPython 3.10 or later.

`workload.cases(seed)["strip-inspection"]` gives an immutable tuple of readings
and a list of requests. A synthetic gauge measures signed deviations along
a strip of 4096–4607 samples. Each reading is the difference of two draws
from 0 through 31 and lasts 2–5 samples, clipped at the strip end. All draws
use a local `Random(seed)` and scale its `random()` output to integers.

The inspection point moves from boundary 0 to N in 40 steps and back in 40,
with an idle request at the turn. Interior positions vary by up to 12 samples
from the rounded-down grid. Each stop has 32–56 overlapping windows reaching
80–320 samples independently on either side, clipped to the strip. It repeats
the first window, probes two samples on either side, queries both pieces split
at the stop and includes an empty interval.

`special(spec).apply(request)` accepts any tuple of half-open intervals
`[left, right)` within the strip. Each result gives the minimum and its first
zero-based index in the original strip. Order and duplicates are preserved.

```python
from workload import special

gauge = special((4, -2, -2, 3))
assert gauge.apply(((0, 4), (2, 4), (4, 4))) == ((-2, 1), (-2, 2), (None, None))
assert gauge.apply(()) == ()
```

## Reusing a minimum across overlapping windows

A nondecreasing stack finds two boundaries for each index i. Its predecessor
after popping strictly larger values is the nearest earlier reading less than
or equal to the current one. Store one past that predecessor as the lower
bound, or 0 if absent. The index that eventually pops i is the next strictly
smaller reading, or use N if none exists.

When i from the last nonempty query is still inside the window and the left
endpoint meets its lower bound, i is the first minimum from that endpoint
through i. Otherwise start at the left endpoint. Follow strictly smaller
readings while they remain inside the window. Each jump preserves the first
minimum through the new index. Once no jump fits, the remaining readings
cannot improve it. This works in any request order.

Each index enters and leaves the stack at most once. Construction takes O(N)
time and space. A batch of Q intervals takes O(1 + Q + J) time for J jumps
and O(Q) output space. Overlap can save jumps. The 63 possible levels limit
each interval to 62 jumps even without reuse. On unrestricted, strictly
decreasing data a single query can take linear time.
