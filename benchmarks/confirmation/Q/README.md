# Checking which calls a batch runner really made

A one-item batch exposed two problems in the public `cached` baseline. It can return the right answer and report zero evaluations. It can also raise `TypeError` after a perfectly good record constructor succeeds. Both failures involve a callback with an ordinary attribute named `cache_info`.

All 13 published methods passed the existing S audit. The supplementary checks found no failures in A through H, the frozen version 0.6 selector, `direct`, `grouped` or `onepass`. The same two findings appeared only in the default-key path of `cached`. Both projected controls passed. This diagnostic leaves the published rankings unchanged. It provides no evidence that the timing workloads exercised either failure.

## Reproduce the checks

Use CPython 3.10 or newer with the standard library. Run the first command in this directory. In the second command, point `--public` at the checkout's `benchmarks/universal` directory. Its sibling `holdout2/frozen` supplies the preserved selector.

```sh
python3 -B check.py
PYTHONHASHSEED=280173 python3 -B check.py --public path/to/speedups/benchmarks/universal --json
```

Omit `--json` for a short table. The self-test raises on unexpected behavior. Public findings are reported as data so they can be investigated individually. A successful process exit only means the checks ran. Inspect `probe.ok` and `probe.failures` for each method. The public replay agreed on CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3.

For another runner, import `audit` from `probe.py`. Its only argument is a callable with the public `run(fn, items, key=None)` interface.

```python
from probe import audit

def direct(fn, items, key=None):
    return [fn(x) for x in items], len(items)

report = audit(direct)
assert report["ok"], report["failures"]
```

## Two minimal examples

With the public `baselines.py` and its preserved dependency on the import path, the following examples need no test instrumentation.

```python
from collections import namedtuple
from functools import cache
from baselines import cached

def successor(x):
    return x + 1

successor.cache_info = cache(abs).cache_info
print(cached(successor, [3]))  # ([4], 0) despite one evaluation

Record = namedtuple("Record", "cache_info")
print(cached(Record, [3]))     # TypeError after constructing Record(3)
```

`functools.cache(fn)` copies attributes from `fn` onto its wrapper. The baseline later invokes `lookup.cache_info()` to count misses. In the first example it reads an unrelated empty cache. In the second, a field descriptor shadows that method. The same descriptor problem affects `cache_clear`. The probe independently counts actual calls, using a frozen slotted record to observe construction.

A local forwarding function keeps those attributes off the accounting wrapper. The `_forward` control in `check.py` exercises this pattern and passed both audits on 3.10.22 and 3.15.3. The extra dispatch on misses could affect timing and would need new measurements.

```python
@cache
def lookup(x):
    return fn(x)
```

## How the independent check works

Each replay covers 25 outer batches with 2,944 positions. Thirteen use a projection and ten raise an expected error. Direct evaluation makes 2,914 outer calls including the failures. Recursive mapping adds 35 inner batches and 175 inner calls for direct evaluation. Reuse can change those counts. The inner results feed the outer computation, while each level has its own trace and expected count.

The fixtures include cyclic unhashable lists, dictionary records sharing a buffer, `None` as both key and answer, and equal lists whose projected types differ. Read-only memory views and bytes can share a key. Distinct numeric keys and custom tokens deliberately collide. Other tests exercise non-Boolean equality results, unhashable replies and callable objects without a truth value.

The oracle groups keys with a real dictionary. It pins the first observed call in each group to the first input position for that group, requiring the original object. It fits optional calls between these positions from right to left by identity. Taking the latest possible match leaves every earlier call as much room as possible. A failed fit therefore rules out every valid assignment. A successful fit gives an explicit assignment even when two positions share one object.

The self-test independently enumerates position subsets for all words of length zero through four over three identities and two keys. It checks every trace up to one call beyond the input length, including an equal but foreign object. Exactly 419 of 120,605 traces are legal. Four valid controls pass and 15 broken controls trigger their intended diagnostics.

## Boundaries

- Projections can be eager, repeated or omitted. An error must stop further evaluations. Reprojecting the failing item during cleanup can be legitimate even when the same object occurs again later. A late projection is flagged only for an identity exclusive to the suffix.
- Repeated references to one NaN belong to the same dictionary class even though `nan == nan` is false. The error fixtures use this class identity to trigger a real callback failure. Ordinary exceptions must propagate unchanged. As in S, `StopIteration` may become `RuntimeError`.
- As in S, a tuple subclass can hold the exact answer list and integer count. The separate timing driver checks for an exact tuple, so return a plain pair for benchmark use. Answer types are checked because coercing `False` to `0` changes serialization.
- Unhashable default keys, unstable projections, inconsistent hashes, nontransitive approximate equality and answers that depend on fresh identities fall outside these tests. Their failures would not establish a bug here.
- Snapshots check inputs, previous answers and late calls at selected points. Temporary edits between observations and unused retained state can escape detection. Timing decisions can change the path exercised. A clean report is finite evidence.
