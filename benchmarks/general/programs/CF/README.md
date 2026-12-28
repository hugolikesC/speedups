# Reusing summaries after point edits

A job is `(operation, initial, edits)`. The initial sequence and the sequence of edits are tuples. Each edit replaces one existing record at a zero-based index with a new value. Each implementation returns a tuple containing the initial answer followed by the answer after every edit, including no-ops. Empty input has score zero and permits no edits.

| Operation | Record | Answer |
|---|---|---|
| `jobs` | Pair of nonnegative integer release time and duration | Finish time on one machine starting at zero, processing jobs in the given order and waiting for each release |
| `text` | Byte fragment, possibly empty | Longest line in the concatenation, in bytes, excluding LF separators |
| `tank` | Unsigned 32-bit level reading | Largest drop from an earlier reading to a later one, or zero if none |

The first edit splits the widest line. The second replaces the last fragment with a four-byte line.

```python
from trial import direct, strong, optimized

job = ("text", (b"abc", b"de\nf"), ((0, b"a\n"), (1, b"defg")))
assert direct(job) == strong(job) == optimized(job) == (5, 2, 4)
```

## Cache and controls

The reusable unit is a summary of a contiguous span. A stable position supplies its cache key. Edits identify exactly which records could invalidate previous work, so the cache needs no content hashes or history of earlier versions.

* `direct` scans the current sequence after each effective edit. The text path uses native byte joining and splitting.
* `strong` keeps a flat array of blocks of width ⌊√n⌋. It rebuilds just the edited block and folds the summaries in order only when that block's summary changes. This width balances record visits with summary joins. Their actual costs can differ, particularly for native byte operations.
* `optimized` builds an ordered binary reduction tree over eight-record blocks. It rescans the edited block and repairs the path to the root. Once a full summary matches its cached predecessor, every ancestor is unchanged and repair stops. Empty padding has an identity summary.

The joins preserve order. A schedule maps incoming time t to max(t + total duration, finish from zero). Composition combines two such maps. Text carries the longest line, leading and trailing widths, and whether the span has no LF. A crossing line joins the left suffix to the right prefix. A tank span keeps its peak, low and maximum drop. The largest crossing drop is the left peak minus the right low. Exact equality must cover the whole summary because a changed boundary can affect a neighbor even if the local answer stays fixed.

All methods copy the outer sequence once, own their state for one call and materialize every answer. For n fixed-size records and q edits, setup takes O(n), storage including output takes O(n + q), and the worst-case work per change is O(n), O(√n) and O(1 + log n) respectively. Text additionally pays for the bytes compared or rescanned, including temporary joined buffers and split lines. The tree can lose on small sequences or short histories. Insertions and deletions that shift positions would need a different structure.

Run `python3 -B check.py` from this directory with Python 3.10+. The four jobs from `cases(seed)` exercise scheduling, document layout, sensor corrections and a small frequently changed schedule. Checks also cover partial blocks, empty spans, seams, repeated edits, extreme levels and saved replies.
