# Stable ranking with native tie handling

For standard GIL-enabled CPython 3.10 or newer, run the following from this directory using a matching C compiler on macOS or Linux.

```sh
python3 -IBS build.py
python3 -IBS -X dev -bb check.py
```

```python
from _rankruns import rank

rows = ((2, "Moss"), (1, "Elm"), (2, "Fern"), (3, "Oak"))
assert rank(rows, lambda r: r[0], lambda r: r[1], limit=2) == (
    (1, "Elm"), (2, "Fern")
)
```

Use a plain tuple, a nonnegative exact integer limit or `None`, and pure total key functions whose results may be skipped. Each function must stick to one exact type from `int`, `str` and `bytes`. Only observed keys can be checked. The result contains references to the original rows, preserving input order on complete ties.

Ranking shelf numbers alone puts Elm first. The cutoff crosses shelf 2, so both titles on that shelf matter. Titles on shelves 1 and 3 are skipped. A zero limit, empty input or singleton skips both callbacks.

## How it works

One primary call per occurrence supplies the initial ordering. A request for one keeps the earliest group of minima. Larger batches of at least 128 signed 64-bit integer keys use stable counting passes on just the bytes that differ, after flipping the sign bit. An ordered integer batch can skip those passes.

The other batches use stable merging, including any batch with an oversized integer. Whenever a merge stops early, a discarded row already has at least the requested number of strictly smaller keys in its own part. Equal boundary keys survive. Only tied groups intersecting the output trigger secondary calls, one per member. The same ordering routine sorts each such group in its original order. The final tuple ends exactly at the requested count.

On a 64-bit Mac, the two item arrays and the key ownership table reserve 40 bytes per input row in total. The returned tuple, key objects, stack and callback allocations cost extra. Primary keys are released before secondary calls. Secondary keys are released between groups. No table survives the call.

Worst-case comparison sorting uses O(n log n) comparisons. Integer passes use at most eight scans for counting and eight more for scattering. Small inputs, cheap secondary fields or a single large primary tie may leave too little work to save. Callback costs, long comparisons and loading the extension can dominate.
