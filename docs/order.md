# Sort only the ties that can affect the answer

For direct tuple fields or a mixture of field numbers and functions, see [rank by columns](columns.md). For a file of priorities and JSON labels, see [Sortfile](sortfile.md).

A print shop needs the first two jobs by priority number and then by page count. Each job stores its page count in a JSON ticket. The first job has priority 1. The two jobs at priority 2 compete for the second place. Only those two tickets have to be opened.

```python
import json
from speedups.order import rank_once

jobs = ((2, '{"pages":31}'), (1, '{"pages":80}'),
        (2, '{"pages":6}'), (3, '{"pages":1}'))

def priority(row):
    return row[0]

def pages(row):
    return json.loads(row[1])["pages"]

out = rank_once(jobs, priority, pages, limit=2)
assert out[0] is jobs[1] and out[1] is jobs[2]
```

For a simple control use `tuple(sorted(jobs, key=lambda r: (priority(r), pages(r)))[:2])`. If ties are common and both keys are cheap, also try `sorted(sorted(jobs, key=pages), key=priority)[:2]`. Measure with your own ordering, key costs and output size.

## Choose a route

- **Portable** — `from speedups.order import rank_once` on Python 3.10 or later. The same [source file](../speedups/order.py) can be placed beside a script as `speedups_order.py` and used via `from speedups_order import rank_once`. No package installation or compiler is needed for that route.
- **Compiled** — `from speedups.order import rank_bundled` after [installing a matching native wheel](first-install.md). Its first call loads the ranking extension. Missing native support raises `ImportError`. The function does not download, build or start a service.
- **Within a pipeline** — `Accelerator().rank_once(jobs, priority, pages, limit=2)` uses the portable implementation. `Accelerator.from_bundled()` loads the integer engine on construction and uses the compiled ranking extension on demand. `strategy="direct"` requests the ordinary eager pair sort. With `verify=True` an accelerated call also computes a reference answer and compares every row by identity. This check runs the callbacks again.

## Contract and costs

Use a plain tuple and a nonnegative plain integer limit, or omit the limit for a full ranking. Both callbacks must be deterministic, total and safe to skip. Each must return one homogeneous exact type across the call, either `int`, `str` or `bytes`. Their types can differ. Avoid mixed values, subclasses, NaNs and stateful callbacks. The portable method relies on that input contract. The compiled method checks the keys it encounters. A skipped callback cannot validate an input.

Both implementations return a plain tuple of the original objects in ascending order. Complete ties retain input order, including repeated references. A zero limit, empty collection or single row needs no key calls. Otherwise each input occurrence gets one primary call. The secondary callback runs once per occurrence in each tied group touching the output. That includes every contender tied at a cutoff, even when only one remaining place is open. The functions keep no trained state or stored answers.

The portable implementation combines the moving cutoff from [DC](../benchmarks/accelerator/ties/entries/DC/README.md) with dictionary grouping and local tie sorts. At most 64 requested rows and at most a quarter of the batch trigger the moving cutoff. Other requests use dictionary groups. The compiled implementation uses [Chains](../benchmarks/accelerator/native-ties/buckets/README.md), which links row positions and can keep a limited set of primary groups. Both can use linear extra memory. A large tie can require all secondary calls. Unusually costly equality or many hash collisions can make a Python dictionary a poor choice.

## What was measured

On 72 reserved synthetic jobs of 4,096 rows, the selected [compiled kernel](../benchmarks/accelerator/native-ties/RESULTS.md) took 48.13 and 51.16 ms in total on CPython 3.13 and 3.15. The fastest fixed Python control grouped rows in a dictionary. It took 67.95 and 70.48 ms in the same comparison. Those are sums of medians on one Apple Silicon Mac with modules and inputs ready. Some jobs took longer.

The [portable research candidate](../benchmarks/accelerator/ties/RESULTS.md) used two eager passes on large requests. It lost to the fixed grouping control in total. The portable package function instead groups such requests. The original timings apply only to the implementations used in those experiments. Module import, installation and reading files can dominate short jobs.
