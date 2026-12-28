# Snapshot statistics and callback counts

`analysis.py` takes a sample `(scan, merge, documents)`. The documents are an
ordered list of whole `bytes` snapshots. Each snapshot requires one reply,
including the first, empty snapshots and repeats. Callbacks are deterministic
and satisfy `merge(scan(a), scan(b)) == scan(a + b)` in that order.

```python
from analysis import account, describe

class FullScan:
    def __init__(self, scan, merge):
        self.apply = scan

sample = (bytes, bytes.__add__, [b"aba", b"abba", b"abba", b""])
stats = describe(sample)
assert (stats["prefix_bytes"], stats["suffix_bytes"]) == (6, 1)
counts = account(FullScan, sample)
assert (counts["scan_calls"], counts["scanned_bytes"]) == (4, 11)
```

## Input statistics

`describe(sample)` returns `replies`, `total_bytes`, `min_bytes` and `max_bytes`
without calling either callback. An empty list gives all zeros.

* `duplicate_documents` counts every occurrence after the first of the same
  byte string. `duplicate_bytes` sums the lengths of those occurrences.
* `unchanged_documents` and `unchanged_bytes` count the subset equal to the
  immediately preceding snapshot.
* `prefix_bytes` and `suffix_bytes` sum matching edge lengths across adjacent
  pairs. Take the longest prefix first, then the longest suffix remaining
  in both strings. Equal snapshots contribute their entire length to the
  prefix. For `aba` and `abba`, the prefix is `ab` and the suffix is `a`.

Each edge search bisects the possible length and compares only the interval
beyond the confirmed match. The intervals shrink geometrically, so edge work
is linear in total input size plus the number of snapshots. For short lists,
the first equal occurrence is found by exact list search. With n snapshots
of at most L bytes this can cost O(n²(L + 1)) overall. Temporary slices take
O(L + 1) space. No separate document history is kept.

## Callback accounting

`account(make, sample)` constructs one engine with unhashable forwarding
callbacks and calls `engine.apply(data)` once per snapshot in order. It reports
`replies` and the following integer counts.

* `scan_calls`, `scanned_bytes` and `merge_calls` include construction. Every
  scan contributes its argument length, including repeated or overlapping data.
* The same names with `setup_` count construction alone. With `peak_` they
  give independent maxima of the per-reply increments, excluding setup.
  Peaks are zero when there are no replies.
* `scan_skips` and `merge_skips` count replies with no calls of the indicated
  kind. `callback_skips` counts replies with neither kind. A reply with only
  an empty scan contributes to `zero_byte_replies` and still uses a scan call.

Accounting assumes sequential, successful calls. It forwards summaries
unchanged and discards replies without checking correctness. It uses a fixed
number of counters and adds O(1) bookkeeping per callback and reply.
Counts exclude any internal engine work outside the two callbacks.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The checks compare every pair of binary strings up to length four against a
direct reference, exercise cached and merge-only replies, and verify counts
for a range of three-byte split scans.
