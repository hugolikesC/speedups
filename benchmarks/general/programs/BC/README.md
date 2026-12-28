# Skipping unchanged stretches of a running calculation

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks use an independent full replay, retained replies, all pairs of
three-line change and restoration subsets, and mixed edits across bit
boundaries. They also report row evaluations, including the initial build.

## Contract

`cases(seed)` returns four immutable jobs. Pass a job to `direct`, `strong`
or `optimized` in `trial.py`. A job is `(kind, initial_rows, requests)`.
Each request is `(patch, k)`. Apply the patch's zero-based
`(index, replacement)` pairs in order, then report the first k outputs.
Rows have fixed positions, and k ranges from zero through the row count.
The result is a tuple of complete, ordered reply tuples.

- **Stock** starts at 32 units. Add each signed receipt or sale and clamp
  the balance to 0–64. Report the new balance and signed excess. A negative
  excess denotes unmet demand.
- **Document** replaces the leading `* ` of each list line with its
  one-based number, a period and a space. A non-list line resets the count.
- **Sensor** starts at zero. Each packet gives an optional absolute starting
  value followed by four signed deltas. Return all four successive readings.
  The fourth job uses the same decoder with no resets. Corrections to the
  first packet then propagate to the end.

```python
from trial import direct, strong, optimized

rows = ("* one", "* two", "pause", "* three")
requests = (((), 4), (((0, "intro"),), 1), ((), 4))
job = ("document", rows, requests)
expected = (("1. one", "2. two", "pause", "1. three"),
            ("intro",), ("intro", "1. two", "pause", "1. three"))
assert direct(job) == strong(job) == optimized(job) == expected
```

Here the short reply leaves a changed counter at the start of line two.
The third request repairs through `pause`, where the old and new counters
agree. The last line can be retained.

## Algorithms

Direct uses a specialized loop per application. Both incremental methods
save the state before each row, its output, and up to four complete replies
by size. Real changes invalidate cached replies extending past the earliest
edit. Rows beyond the longest prefix computed so far are evaluated on first
demand. All setup, validation and output construction happen inside the call.

Strong tracks a single interval from the earliest through the latest pending
change. It restarts from the preceding state and stops once past the last
change with matching outgoing state. Optimized tracks pending positions
in one integer. It starts at the lowest set bit and stops at the first
matching outgoing state, clearing every bit crossed. It then jumps to the
next pending position. A request ending before convergence marks the next
row for repair. Even when states match, the current row's output is replaced.

This relies on a deterministic transition from immutable state and row to
new state and output. Between pending positions every stored transition
still agrees with its input row and predecessor state. Starting from the
first pending position restores that invariant one row at a time. After
convergence it holds up to the next pending position. Saving a pending
boundary on a short read maintains the same guarantee for later extensions.

## Costs and limits

For n rows both caches allocate O(n) slots plus returned replies. A batch
of b writes checks b replacements and at most four cached sizes. A missed
reply packs k references, with an extra temporary slice for short prefixes.
A hit can share the saved tuple. The incremental methods evaluate newly
demanded rows and every row in their respective repair runs. Direct evaluates
k rows per request. In the worst case all three evaluate the entire prefix.

For r repair runs, integer bit operations can touch O((b + r) times the
number of integer digits in an n-bit mask) digits, in addition to row work.
The mask suits small tables with separated edits and frequent state resets.
Dense edits, cheap transitions, long dependency chains or very large masks
can erase the benefit. Neither cache handles insertions that shift indices.
