# Rolling weather lows

`workload.cases(seed)` returns `{"rolling-weather-lows": (spec, requests)}`.
Each position in the immutable tuple `spec` represents five minutes at a
synthetic station. Values are tenths of a degree Celsius in half-degree steps.
Each day starts at dawn, warms for ten hours, then cools toward the next dawn.
A small random offset holds for each half hour. Quantization creates plateaus
and repeated lows.

After two days of history, each request covers one six-hour shift. Every half
hour it asks for minima over the last 1, 6, 24 and 48 hours, optionally 12
hours, and the time since dawn. The last window resets to empty at dawn.
Some shifts repeat a query and one shift issues no queries. A local
`random.Random(seed)` supplies the daily temperatures, offsets and schedule.

## Query and algorithm

`workload.special(spec).apply(request)` accepts a tuple of half-open ranges
`(left, right)` with `0 <= left <= right <= len(spec)`. It returns a tuple in
request order, keeping duplicates. Each answer is the minimum with its first
zero-based index in the original series, or `(None, None)` for an empty range.

```python
from workload import special

station = special((4, 1, 1, 3, 1, 0))
assert station.apply(((0, 5), (2, 5), (6, 6), (0, 5))) == (
    (1, 1), (1, 2), (None, None), (1, 1)
)
```

A first minimum after the left endpoint must be strictly colder than its
predecessor. Otherwise that predecessor is lower or ties earlier. Store only
these strict falls in a sparse table of lexicographic minima of
`(temperature, index)` pairs. A prefix count through index `i` maps the
interior candidates of a nonempty range to
`[prefix[left], prefix[right - 1])` in the fall list. Two overlapping or
adjacent blocks of the largest fitting power of two cover that slice when it
has candidates. Compare their minimum with the left endpoint, which wins ties.
This also handles windows starting partway through a plateau.

For N readings and D falls, construction takes O(N + D log(D + 1)) time and
space. A batch of Q intervals takes O(1 + Q) time and O(Q) output space.
The index is static and accepts arbitrary query order. Sustained cooling can
produce N − 1 falls, giving O(N log N) worst-case storage. Updating readings
requires rebuilding the index.

Run `python3 -B check.py` from this directory or pass the path to `check.py`
from any directory. The checks use seeds 1 and 2 and compare with direct scans.
