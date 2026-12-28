# Terrain profile

`workload.cases(seed)["terrain-profile"]` returns a tuple of elevations and a
list of requests. The transect crosses five islands, one much wider than the
others. Each island interpolates between irregularly spaced elevation samples,
rounding down to whole metres above the lake. Water samples have elevation
zero. For each nonempty window the generator draws a length between
`N // 8` and `2 * N // 5` inclusive and scatters the start over the legal
positions. The first window deliberately crosses a shoreline. Requests also
include duplicates, empty windows and an empty batch.

`special(heights).apply(request)` accepts a tuple of half-open index intervals.
Each answer is the minimum elevation and its first **absolute** sample index.
Empty windows return `(None, None)`. The result preserves order and duplicates.

```python
from workload import special

profile = special((4, 0, 0, 6, 2, 2, 5, 0, 3))
assert profile.apply(((2, 7), (3, 7), (7, 7), (3, 7))) == (
    (0, 2), (2, 4), (None, None), (2, 4)
)
```

For each possible start the index stores the next sample at the global
minimum, including the start itself. An extra sample at index N marks a miss.
If the stored index is strictly below the right endpoint, it is the first
minimum in the window. This handles long crossings in constant time.

Dry windows use blocks of size `B = 1 << (N.bit_length() // 2)`. Each block
stores its least (elevation, index) pair. Only an edge block whose winner
falls outside the window needs a new scan. A single-block window is scanned
directly. Taking the lexicographically least pair across these pieces breaks
ties by earliest index.

Construction takes O(N) time and space. A dry window of length L costs
O(B + L/B) time and temporary space, at worst O(√N). A batch of Q windows
also needs O(Q) output space. The shortcut depends on windows reaching the
lake. On profiles with an isolated low point most windows may use the block
search.

Run `python3 -B check.py` in this directory. The checks compare against a
direct scan on both seeds, new windows and every interval on small profiles.
