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

A key function must itself be pure and defined for every input. Sampling may examine keys out of order. Exceptions from the main operation propagate. The last statistics then refer to the previous successful batch.

## Bounded streams

For a file or other long stream, use `operation.stream(items, batch_size=4096)`. The method buffers one chunk, computes it fully, and yields its answers before reading the next chunk. Each chunk gets a fresh decision and cache. The statistics refer to the latest completed chunk. A single ordinary call materializes a finite iterable and may retain one result per distinct key until the batch completes.

## What the selector observes

The first 64 items or the entire shorter input form the sample. Repeated keys there share a calculation. The code compares elapsed time for the actual distinct calculations with grouping cost. When the head is highly repetitive and the sample cost is uncertain, it checks keys in three later stretches. No additional calls to the operation are needed for calibration.

The chooser estimates whether saved evaluations can repay dictionary lookups. It can still make the wrong choice. Timing noise, changing input order, expensive hashing or changes in the cost of one call can all shift the result. In particular, many unique and expensive inputs can create a dictionary with little reuse. Use `stream` to bound memory. For already understood workloads a plain loop, explicit grouping or [the standard-library cache baseline](../benchmarks/adaptive.py) can be simpler.

The first [independent test](../benchmarks/README.md) found several losses when the input changed partway through. See the [performance report](../reports/adaptive.md) and [complete samples](../benchmarks/adaptive.json). Run `python3 -B benchmarks/adaptive.py` from the repository root to reproduce the comparison on synthetic data.
