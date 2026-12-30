# One stable ranker for functions and tuple fields

`_frontier.rank(rows, primary, secondary, limit=None)` returns original row objects in a plain tuple. Rows sort by increasing primary key, then increasing secondary key. Complete ties retain input order. The optional limit takes a prefix.

```python
from _frontier import rank

rows = ((5, "Oak"), (1, "Elm"), (5, "ash"), (7, "Yew"))
assert rank(rows, 0, lambda r: r[1].casefold(), 2) == ((1, "Elm"), (5, "ash"))
assert rank(rows, 0, 1, 2) == ((1, "Elm"), (5, "Oak"))
```

The first request normalizes the spelling of each title tied on 5. The second compares the original strings, for which the uppercase O precedes the lowercase a. Neither request needs the titles on 1 and 7.

## Build and check

Use matching headers and a C compiler on macOS or Linux with a standard GIL-enabled CPython 3.10 through 3.15. Choose an output directory for your interpreter. Omitting `--out` places the module beside the source. Add the selected directory to the import path when using the module.

```sh
python3 -IBS build.py --out ./modules
python3 -IBS -bb -X dev check.py --out ./modules
```

## Contract

- Supply a plain tuple of rows. Each key can independently be a pure, total function or an exact nonnegative integer naming a zero-based field in each exact tuple row. With two callbacks, rows can be arbitrary objects. A boolean is invalid as an index or limit.
- Keys observed for one criterion must share an exact built-in type from int, str or bytes. Types for the two criteria can differ. Callback order and skipped evaluations must be safe. Only accessed fields and observed keys can be checked. Exceptions from requested operations propagate.
- Supply `None` or a nonnegative integer limit. Zero, empty input or a single row skips both keys. Otherwise each occurrence gets one primary evaluation. A secondary evaluation is needed for every member of each tied primary group intersecting the output. This includes members beyond the cutoff. No other secondary evaluations run.

## How a short request works

For k requested rows out of n, the method uses a heap when 4k ≤ n. Its root is the largest primary key among k retained rows. A separate array remembers additional positions with that same key. A larger key can never qualify because the boundary can only decrease.

When a smaller key arrives, one retained row leaves the heap. If the boundary holds, that evicted position joins the array. If the boundary falls, all the old extra positions can be dropped. Earlier exclusions could only have been at or above the old boundary, so the new tie group is complete.

The method sorts the retained entries before resolving ties. It includes the extra positions in a second heap for the final group, using each original position to decide ties. A group with thousands of matching keys can contribute one winning row even when that row arrived last.

Short requests keep k key records and at most n − k additional positions, with some spare array capacity. Worst-case comparison work is O(n log(k + 1)). A large tie can require all secondary keys. A long descending input can replace the boundary many times.

## Larger requests

For larger outputs the method stores all n records. Stable byte passes handle blocks of at least 128 signed 64-bit integer keys in encounter order. Smaller blocks and other keys use a heap ordered by key and original position. If an oversized integer appears, exact Python comparisons can read the retained original keys without calling the function again. The general worst case needs O(n log n) comparisons and O(n) auxiliary storage, plus key objects and result references. Comparison and key extraction costs depend on the data.

The key conversion and stable integer ordering adapt the earlier native ranking implementation in `rankruns.c`. The bounded heap and additional row positions are specific to this implementation. It uses no information about particular applications or previous calls.
