# Range minima with a 16-way segment tree

`make(spec)` takes an immutable tuple of 1 to 2³¹ integers in [−10⁹, 10⁹].
Pass a tuple of half-open intervals to `apply`, with
`0 <= left <= right <= len(spec)`. Each reply gives the minimum and its
first zero-based index in the original tuple. Order and duplicates are
preserved. An empty interval gives `(None, None)`.

```python
from engine import make

tree = make((9, -2, 4, -2, 7))
assert tree.apply(((0, 4), (2, 5), (3, 3), (0, 4))) == (
    (-2, 1), (-2, 3), (None, None), (-2, 1)
)
assert tree.apply(()) == ()
```

The first level stores one minimum pair per complete group of 16 values.
Higher levels take the lexicographic minimum of each complete group of
16 pairs. This breaks ties by original index. Construction stops as soon
as at most 32 entries remain. A shorter final group at any level stays
available in that level and needs no padding.

A query scans up to 32 entries directly. For a wider span, it separates
the two partial groups from the complete groups and promotes only the
latter. Every promoted span is nonempty because two partial groups cover
at most 30 entries. The iterative search combines the minimum pairs from
each level. It then checks the original left and right fragments, where
only the left can win a tie with the current answer. Each search for a
value's first index stays inside its scanned slice.

Setup takes O(N) time. The tree retains the input and stores at most
N/16 + N/256 + … = N/15 node references, plus the first-level pairs.
For width w, each query takes O(1 + log₁₆(1 + w)) time and O(1) scratch
space. A batch of k intervals uses O(k) output space. The tree is static
and has no request cache. Changing the input requires rebuilding it.
Setup can outweigh the work saved for a few narrow queries.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
