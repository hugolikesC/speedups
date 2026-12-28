# Thresholds over changing records

Run `python3 -B check.py` here on Python 3.10 or later. The check compares all three implementations with independent full recomputation on both seeds, small histories and boundary cases.

Each function takes `(operation, initial_rows, frames)`. A frame is `(edits, threshold)`. Apply each `(index, replacement)` in order, then return whether the sum of the current row scores reaches the threshold. The result is a tuple of Booleans in frame order. Indices are zero-based. The number of rows stays fixed. Rows and edit batches are immutable, and repeated writes are legal.

| Operation | Row | Score |
|---|---|---|
| `page` | Tuple of 1 to 8 word widths, each 1 to 24 columns | Lines after greedy wrapping at 24 columns with one space between words |
| `dispatch` | Tuple of jobs given as integer release time, duration and deadline | 1 if all jobs finish on time in order, starting each as early as possible from time zero, otherwise 0 |
| `sensor` | At least two unsigned readings in a bytes object | 1 if the mean absolute difference between consecutive readings is at least 80, otherwise 0 |

```python
from trial import direct, strong, optimized

# Two paragraphs initially fit on two lines. The edit forces a wrap.
job = ("page", ((12, 11), (24,)), (((), 3), (((0, (12, 12)),), 3), ((), 2)))
assert direct(job) == strong(job) == optimized(job) == (False, True, True)
```

## Three ways to decide

- `direct` scans in row order until the threshold is reached or the remaining rows cannot suffice.
- `strong` computes the exact total once, then adjusts it by the difference between old and new scores on every edit.
- `optimized` keeps exact scores where available. The sum of known scores is a lower bound. Adding the maximum score times the number of unknown rows gives an upper bound. The maximum is 8 for wrapping and 1 otherwise. Only when the threshold lies above the lower bound and at most at the upper bound does the algorithm evaluate a pending row. An edit removes a known score and queues its index once. The oldest pending row goes first, giving untouched rows a chance to settle the question before frequently edited rows. A batch at least as large as the collection discards cached state and uses the direct scan.

For N rows, U edits and Q frames, all methods use O(N + Q) space including results. Direct makes at most NQ row evaluations. Strong makes N + U. Between dense batches, each row version is evaluated at most once by the queue. A dense batch pays for at most N discarded scores and N direct evaluations, giving at most N + 2U evaluations overall. Queue setup, edits and other work outside scoring take O(N + U + Q) in total.

The first three streams each have 80 rows and 40 decisions. Each refresh changes 10 of the same 16 active positions and every third refresh also changes one other row. Two decisions use a threshold near the expected total. The fourth stream has 48 crews and 12 decisions, replacing all schedules on every refresh.

Rapid turnover, cheap scores and tight thresholds can erase the benefit. A changing first row that alone suffices can make a FIFO search inspect the entire remaining collection before returning to that row. Reuse requires pure independent scores, valid bounds and explicit edits for all changes. The identity of a deciding row is unobservable.
