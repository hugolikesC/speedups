# Video charts

`cases(seed)["video-charts"]` returns `((initial, k), requests)`. Each ID is
an index into the initial tuple of recent view counts. A request replaces
the counts for its distinct `(ID, count)` pairs. After the entire batch,
`apply` returns the top `k` IDs by decreasing count, with smaller IDs first
on ties. An empty batch reads the current chart. The specialist accepts
signed integer scores in `[-10**12, 10**12]` and `1 <= k <= N <= 2**31`.

The synthetic library has 6,144–8,192 videos in series of 32 consecutive
IDs. Four featured series compete for 96 places. Each burst follows the
higher-ranked of two draws from the leading 96 featured episodes for 2–6
nonempty polls. A poll recounts 1–16 neighboring episodes, sometimes with
one independent update. Counts can rise, fall as views expire, or stay
unchanged. The 80–96 polls include empty reads. Audience spikes can bring
other videos onto the chart.

```python
from workload import special

chart = special(((10, 7, 7, 2), 2))
assert chart.apply(()) == (0, 1)
assert chart.apply(((0, 3), (3, 7))) == (1, 2)
assert chart.apply(((3, 9),)) == (3, 1)
```

## Specialist

Let `M` be the smallest power of two at least `N`. The key
`ID - count * M` orders videos best first and its low bits recover the ID.
The engine keeps every key and a sorted list of exactly the IDs whose
keys are at most a stored limit. Initially the list holds the best
`C = min(N, k + max(8, k // 8))` IDs, including a reserve below the chart.

Each ID occurs at most once per batch, so its old key reveals membership.
The engine appends entrants and keeps demotions until sorting. If the
kth key still meets the limit, every omitted video ranks lower. The
engine removes demotions and, if necessary, trims to C and tightens the
limit. Otherwise it rebuilds from all keys. A batch that leaves the list
and its keys untouched reuses the previous immutable answer.

For `b` edits the unchanged path takes `O(1 + b)` time. Sorting `m`
candidates takes `O(b + m log(m + 1))` including the reply, where
`m <= min(N, C + b)`. Construction and refills cost `O(N log(N + 1))`.
Repeated demotions can force a refill on every call. Peak engine storage
is `O(N)`. The generator models clustered reporting on featured series.
It does not model uniform traffic across the library.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
