# Index just the occurrences requested

A log viewer, a sensor analysis tool and a queue browser all need the
position of a particular occurrence. They can share the same incremental
index even though their final answers differ.

## Contract

`cases(seed)` supplies four frozen jobs. Each of `direct`, `strong` and
`optimized` accepts one `(operation, column, data, requests)` tuple, reads
requests in order and returns a tuple of complete answers. All ranks and
offsets are zero-based. The index is local to one job.

| Operation | Source and requests | One answer |
| --- | --- | --- |
| `line` | Raw bytes, `data=None`, line number | Bytes without the LF separator, or `None` beyond the last line. A final LF leaves an empty line. |
| `gap` | Event bytes and a parallel tuple of integer ticks, `(code, lo, hi)` | Tick at occurrence hi minus tick at occurrence lo of the code, or `None` if missing. |
| `page` | Tuple of queue labels and parallel tuple of records, `(label, offset, count)` | Matching records in arrival order after skipping offset matches. Return at most count, or all remaining matches for `None`. |

Use immutable input tuples, nonnegative indices and counts, byte codes
0–255, lo ≤ hi, and ordinary integer or ASCII string queue labels. Parallel
columns have equal length. Queue selection keeps duplicate records. The
fourth job exports every active queue once, challenging sparse lookup.

```python
from trial import direct, strong, optimized

job = ("gap", bytes((4, 7, 4, 4)), (2, 6, 9, 15),
       ((4, 0, 2), (4, 1, 2), (7, 0, 1)))
assert direct(job) == strong(job) == optimized(job) == (13, 6, None)
```

## Methods and limits

**Direct** seeks from the beginning for each request using built-in byte
search or tuple lookup. **Strong** splits the log with `bytes.split` or
groups actual ticks or records in one pass. Both include setup and final
materialization.

**Optimized** records matching positions separately for each requested
label and resumes at its first unexamined position. An exhausted cursor
also answers future misses. Extending a list preserves its earlier ranks.
Consumers use the requested portion immediately and never return private
lists. After the cursors collectively traverse four column lengths, the
next necessary extension replaces them with a full index in original
order. This threshold bounds rescanning without predicting future requests.

With N source items, Q requests, S positions traversed by cursors and R
output bytes or records, the incremental path takes expected O(Q + S + R)
work for bounded labels and ordinary hash costs. Each distinct occurrence
is appended at most once before conversion. A final extension can cross
the budget by at most N, so S ≤ 5N. Conversion costs another O(N) pass.
Storage beyond output is proportional to cursor entries and discovered
positions, at most O(N + 1) even for repeated absent labels. All setup,
discovery, conversion and release occur in the call.

The approach targets repeated access to short prefixes of a few occurrence
lists. For dense exports the eager control avoids cursor setup, duplicate
scans and position indirection. For a single request direct search avoids
index maintenance. The scan budget counts source positions, so it treats
native byte scans and tuple comparisons alike despite different costs.

Run `python3 -B check.py` here with Python 3.10 or later. It loads the trial
by path, compares both seeds with a separate oracle, and checks empty
sources, missing labels, changing ranks, conversion and saved replies.
