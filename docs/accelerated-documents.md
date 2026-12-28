# Reuse work across complete document edits

A document pipeline accepts a whole byte snapshot on each call. It can save work twice. [SnapshotReducer](revisions.md) reuses exact unchanged blocks, even when the surrounding text shifts. The pipeline can then skip later calculations if a changed document produces the same summary or an intermediate result stays the same.

For example, each byte in a stock register can represent one item. Codes 1, 2 and 3 represent products. Other bytes are ignored. The report lists products with two or fewer items.

```python
from speedups.accelerator import Accelerator

products = ("pens", "paper", "clips")

def count(data):
    return tuple(data.count(code) for code in (1, 2, 3))

def add(left, right):
    return tuple(a + b for a, b in zip(left, right))

def low(stock):
    return tuple(i for i, n in enumerate(stock) if n <= 2)

def render(ids):
    return tuple(products[i] for i in ids)

inventory = Accelerator().documents(count, add)
report = inventory.then(low).then(render)
before = b"\x01"*2 + b"\x02"*4 + b"\x03"*4 + b"\0"*4096
assert report.apply(before) == ("pens",)
assert report.apply(before + b"\x02") == ("pens",)
assert report.apply(before + b"\x02\0") == ("pens",)
assert report.stats.bytes_scanned == len(before) + 2
assert report.stats.reused_transforms == 3
```

The second call appends paper. The counts change and the low-stock list stays the same, so the report can reuse the rendered names. The third call adds an ignored byte, so both transformations can be skipped. Each `.then(post)` makes an independent empty pipeline with the extra step. Calling the report leaves the original inventory stream untouched.

## What the callbacks must guarantee

Supply pure, deterministic functions with fixed configuration and immutable, shareable results. Each transformation must depend only on the value it receives. Object identity, side effects and mutable external state cannot determine its answer. For every split, including empty pieces and cuts inside records, the following must hold in value.

```text
merge(scan(a), scan(b)) == scan(a + b)
```

Merging is ordered. For a record that crosses a possible cut, carry enough boundary information to join the pieces exactly. For example, adding independent per-block counts of two-byte line endings would miss a pair split between blocks. See the [split-aware example](revisions.md).

## Reuse and verification

- `auto` and `reuse` use the reducer and retain the last sequence of stage values. A matching stage input authorizes reuse of the entire remaining chain. `direct` scans the complete input and runs every transformation each time.
- Exact reuse keys are plain `None`, `bool`, `int`, `str`, `bytes`, `float` and tuples nested from these values. Types must agree. Float comparisons distinguish signed zero. NaNs never authorize reuse. Other immutable summaries work without verification. The adapter declines to compare them, so their immediate transformation runs again and later steps may still be reusable.
- `verify=True` independently rescans the full input and checks the summary and every intermediate result. It requires the plain types above and compares float bits, including NaN payloads. Disagreement raises `AssertionError`. This check can expose a bad merge even if a later transformation hides it. A successful run only checks the inputs and cuts actually used.

## Lifetime and accounting

`.apply(data)` accepts plain `bytes`, including empty bytes. Use one caller per pipeline at a time. Invalid inputs leave state intact. A callback or verification failure discards reusable state, so the next request starts with a complete scan. Earlier answers and successful counts remain valid. Callback `StopIteration` becomes `RuntimeError`. Reentry into `apply`, `then` or `clear` during processing raises `RuntimeError`. Use `.clear()` to release stored values and reset counters while keeping the callbacks.

`.stats` returns an immutable snapshot of successful work. `requests` counts complete inputs. `scans`, `bytes_scanned` and `merges` count callback calls and total bytes passed to the scan callback. `transforms` and `reused_transforms` count executed and skipped post-processing steps. These counters exclude verification, equality tests and the work of finding unchanged blocks.

The adapter retains one reduction and at most one output per transformation. Large summaries can still consume substantial memory. Comparing them can cost more than simply running a cheap transformation. For one-off documents, unrelated inputs or inexpensive scans, compare with the direct strategy.
