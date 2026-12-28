# Camera frame preview

A preview strip shows the six highest quality frames across 48 cameras.
Each camera holds its latest burst of 64 frames. ID `64 * camera + slot`
identifies a buffer position, so a new burst replaces all 64 scores for
that camera. Several winners may come from the same burst.

`cases(seed)["camera-frames"]` returns `((initial, 6), requests)`.
The initial tuple contains 3,072 integer scores. Each synthetic burst has
a nominal quality from 10 through 90 and independent frame offsets from
−10 through 10. Integer grades produce ties. All draws use a local
`Random(seed).random` scaled to the desired range and truncated before
adding the lower bound.

The 72 requests form four groups of 18. Each group has an empty poll and
a full refresh at two distinct random positions. Each remaining request
refreshes 20 through 30 cameras drawn without replacement by a partial
Fisher–Yates shuffle. The stream has at most 135,168 updates.

## Selection

`special((initial, k))` copies the scores. Each call to `apply` commits
a tuple of `(id, new_score)` pairs with no repeated IDs. It returns a
tuple of the first `k` IDs ordered by decreasing score, then increasing ID.

```python
from workload import special

preview = special(((8, 5, 8, 6), 2))
before = preview.apply(())                       # (0, 2)
after = preview.apply(((2, 4), (1, 8), (3, 9)))  # (3, 0)
assert before == (0, 2)
```

After each nonempty batch or the first poll, the engine finds the maximum
and searches that grade and the next three lower integers. Within a grade,
each list search resumes just past the last matching ID. Once this finds
`k` IDs, every omitted frame has a lower score or loses a tie. If four
grades are insufficient, a stable descending sort of all IDs in initial
ID order handles any score gaps. Subsequent empty polls reuse the last
immutable tuple.

For `N` slots and `b` updates, the direct search takes O(b + N) time
because each grade scans at most N positions. Widely spaced scores or
large previews can trigger the O(b + N log N) fallback. Even a single
edit requires a fresh scan. Construction and worst-case space are O(N).
A cached poll takes O(1) time. Generating the sample takes O(N + R·C + U)
time and O(N + R + U) space for C cameras, R requests and U updates.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The checks compare every reply against a full sort of `(-score, id)`
pairs on seeds 1 and 2, stress streams and adversarial examples.
