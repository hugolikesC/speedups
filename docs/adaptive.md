# Should a batch reuse repeated work?

[AdaptiveMap](../speedups/adaptive.py) takes an ordinary function and a finite batch. It evaluates the start of the batch once, then uses the observed cost and repetition to choose between direct execution and a temporary dictionary for the rest. It keeps input order and uses no external service, training process or third-party dependency.

~~~python
import json
from speedups import AdaptiveMap

def invoice_total(row):
    return sum(item["quantity"] * item["price"] for item in json.loads(row))

calculate = AdaptiveMap(invoice_total)
records = ['[{"quantity":3,"price":80}]', '[{"quantity":5,"price":30}]'] * 100
amounts = calculate(records)
assert amounts == [240, 150] * 100
print(calculate.last)
~~~

The decision depends on the host and the cost of the function. The returned values must be interchangeable whichever strategy is chosen. The most recent successful call records the number of inputs, actual function evaluations, skipped evaluations, sample size and chosen path.

## Check the contract

Use this for pure, deterministic operations that return immutable or safely shared values. No cached result crosses a batch boundary. An equal key can still return the same object at several positions in a batch. A function that writes files, reads the clock, generates random samples, changes its inputs or returns a fresh mutable container is a poor fit.

Keys must be hashable and stable. By default, Python dictionary equality defines equivalence. For example, `1`, `1.0` and `True` compare equal. Use an explicit key when your function distinguishes them. Include version or context fields when they affect the answer.

~~~python
from speedups import AdaptiveMap

names = AdaptiveMap(lambda x: type(x).__name__, key=lambda x: (type(x), x))
assert names([1, True, 1.0]) == ["int", "bool", "float"]
~~~

A key function must itself be pure and defined for every input. Extraction, hashing and equality must be stable and nonthrowing. Equal keys must agree on whether the operation succeeds. Otherwise reuse can hide an error on the second record. Sampling may examine keys out of order. Exceptions from the main operation propagate. A callback raising `StopIteration` is treated as a `RuntimeError` so it cannot silently terminate a single batch or an outer iterator of batches. The last statistics then refer to the previous successful batch.

## Bounded streams

For a file or other long stream, use `operation.stream(items, batch_size=4096)`. The method buffers one chunk, computes it fully, and yields its answers before reading the next chunk. Each chunk gets a fresh decision and cache. The statistics refer to the latest completed chunk. A single ordinary call materializes a finite iterable and may retain one result per distinct key until the batch completes.

## What the selector observes

In version 0.6 the first 64 items or the entire shorter input form the pilot. Equal keys there share a calculation. For a longer batch the code compares the measured cost per distinct calculation with a lookup estimate. If the operation looks costly enough, the selector inspects up to 512 more keys. A short tail is checked in full. A longer tail contributes eight separate blocks of 64 keys, one near the end of each eighth. The probe counts only hits against the pilot or previously examined keys. The `sampled` and `sampled_distinct` fields describe the timed pilot, excluding these key-only checks.

The decision rule estimates the work per item saved by reusing results. It chooses reuse when the estimated saving is at least 1.25 times the estimated lookup cost. That cost uses the time to extract and group the pilot keys with a 60 ns floor. A 200 ns allowance is deducted once from the measured calculation time for the pilot. These constants are heuristics. No additional calls to the operation are made for calibration. An explicit key function can run more than once for a sampled item.

The chooser can still make the wrong choice. Repetition that falls between the sampled stretches can go undetected, and repetition confined to those stretches can be misleading. Timing noise, changing input order, expensive hashing or changes in the cost of one call can all shift the result. In particular, many unique and expensive inputs can create a dictionary with little reuse. Use `stream` to bound memory. For already understood workloads a plain loop, explicit grouping or [the standard-library cache baseline](../benchmarks/adaptive.py) can be simpler.

The [counterexamples](../benchmarks/map-limits/REPORT.md) show that a fixed sample can miss arbitrarily many duplicates. Hashing large integers may also cost far more than the original calculation.

The first [independent test](../benchmarks/README.md) found several losses when the input changed partway through. See the [performance report](../reports/adaptive.md) and [complete samples](../benchmarks/adaptive.json). Run `python3 -B benchmarks/adaptive.py` from the repository root to reproduce the comparison on synthetic data.
