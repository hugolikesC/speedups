# Reduce complete byte snapshots

Use `SnapshotReducer` when a source keeps giving you the whole file, you need a fresh summary immediately and you have no edit offsets. An example is counting categories in an inventory where each byte represents one slot.

```python
from speedups.revisions import SnapshotReducer

def stock(data):
    return tuple(data.count(category) for category in range(16))

def add(left, right):
    return tuple(a + b for a, b in zip(left, right))

inventory = SnapshotReducer(stock, add)
before = bytes(range(16)) * 4096
original = inventory.apply(before)
extended = inventory.apply(before + b"\x03\x03")
assert original[3] == 4096
assert extended[3] == 4098
assert extended == stock(before + b"\x03\x03")
inventory.clear()
```

The class is an explicit opt-in. Use it for repeated, related snapshots where scanning costs enough to pay for matching and merging. For a single lookup, a cheap native counter, unrelated inputs or an expensive merge, start with `scan(data)`. Measure the complete sequence including the first call. The reducer uses no clock or per-workload tuning.

## Contract

`SnapshotReducer(scan, merge)` takes two callables. `apply(data)` accepts a plain `bytes` object, including `b""`, and returns the value of `scan(data)`. An answer may be shared. It stays valid after later calls, `clear()` or deletion of the reducer. The reducer requires the following law for **every** split, including those inside records and those with an empty side.

```text
merge(scan(a), scan(b)) == scan(a + b)
```

This denotes equivalent values. The reducer never compares, hashes, serializes or takes the truth value of summaries. They can include `None`. Supply immutable, shareable results and pure deterministic callbacks with fixed configuration. Calls may be skipped, combined differently or made on fragments. Keep data needed for boundary behavior in the summary. For example, simply adding per-block counts of CRLF pairs loses pairs split across blocks. This version preserves them.

```python
def scan(data):
    return len(data), data.startswith(b"\n"), data.endswith(b"\r"), data.count(b"\r\n")

def merge(a, b):
    if a[0] == 0:
        return b
    if b[0] == 0:
        return a
    pairs = a[3] + b[3] + int(a[2] and b[1])
    return a[0] + b[0], a[1], b[2], pairs

lines = SnapshotReducer(scan, merge)
assert merge(scan(b"end\r"), scan(b"\nnext")) == scan(b"end\r\nnext")
assert lines.apply(b"end\r\nnext")[3] == 1
```

The rule need not commute. Rounding a floating-point sum at different split points, decoding arbitrary UTF-8 fragments independently or reading mutable configuration can violate the law. The constructor can check callability only.

Use separate instances for independent streams. Serialize access to each instance. Reentering `apply` or `clear` during a callback raises `RuntimeError`. Wrong argument types raise `TypeError`. If a callback raises, the previous successful snapshot remains available. A callback’s `StopIteration` becomes `RuntimeError` so iteration cannot silently truncate the stream. `clear()` drops the saved revision and resets the admission history while keeping the callbacks. Clear before changing their configuration.

## When work is shared

* Equal bytes reuse the saved answer. First calls, small snapshots under 4 KiB and size changes greater than a factor of two use one scan. Before building an index, an exact prefix or suffix extension can reuse the entire old answer and scan only the added bytes.
* Otherwise the reducer looks for short interior samples at matching or shifted positions. Two promising changes permit building a tree. A failed probe skips probing on the next two ordinary changes. Samples can suggest a plan, but only exact byte equality authorizes reuse.
* An indexed update first matches complete old blocks at both ends. It also searches for old interior blocks at new offsets, within a shared search budget. Small gaps can absorb a neighboring block. If less than a third of the new bytes remain reusable, the reducer abandons the index **before** scanning, uses one direct scan and backs off for four ordinary changes.
* Reused blocks and newly scanned gaps cover the new document exactly in order. An old subtree survives only when one consecutive run of matched blocks covers its entire new interval. All other joins obey the merge law.

Each successful update passes at most the new length in total bytes to `scan`. It uses at most 128 scans and 127 merges. This excludes byte comparisons and searches during discovery. The sum of the indexed interior search window lengths is at most four times the new length. These counts provide no elapsed-time guarantee.

The reducer retains one current input, at most one input length of block bytes, bounded tree metadata and up to 255 summaries. During an update both revisions and temporary work can be live. Memory held by the callbacks, their results and any answers saved by the caller is additional. Exact matching uses neither persistent storage nor deserialization.
