# Choosing when to try an exact shortcut

`gate.py` chooses between a direct computation and a guard that may solve the request cheaply. Use it when the faster route can differ across sources or change with time. See [the measured results](SUMMARY.md) for a win and two cases where a fixed strategy is faster.

## Run locally

Python 3.10 or newer needs only the standard library. Run from this directory.

```sh
python3 -B check.py
python3 -B bench.py --json rerun.json
```

Omit `--json rerun.json` for a console report alone. The checks cover all 65,536 pairs of byte values, 1,093 short integer sequences, date boundaries, callback order, exceptions and a simulated cost reversal. Only the simulation uses an artificial clock. The benchmark checks returned values against expectations built with the fixtures.

## Use on a stream

```python
from gate import DEFER, Selector
from workloads import dates

def shortcut(text):
    return DEFER if "-" in text else ()

search = Selector(dates, shortcut)
assert search.batch(["Packed", "Sent 2031-05-16"], context="shipping") == [
    (), ("2031-05-16",)
]
print(search.stats("shipping"))  # Completed items, guard attempts, comparisons
```

Reuse the selector on successive lists. Keep each list in order and give it one cheap, hashable context such as a device ID. The default context is `None`. Records can be unhashable. The selector stores a fixed number of counters, estimates and settings per context. It retains no input lists or answers. Avoid a unique context per record. Make a fresh selector to clear history.

Use pure, sequential callbacks. The guard must return the exact value of the direct computation or the reserved object `DEFER`. The identity check accepts `None`, zero, false and empty containers as final answers. An incorrect conclusive answer goes undetected. Exceptions propagate immediately and statistics cover only completed blocks. There is no automatic retry.

## How a comparison works

Without a cost hint, two adjacent blocks of up to four items each get opposite routes in random order. A singleton pairs with the next item in that context. Every item contributes an answer. The selector never reruns a successful check to estimate what the direct call would have cost.

If a check costs C and direct work costs D, checking saves D − C on success and costs an extra C on deferral. The D we would like to know on successes is exactly the work we skipped.

Let G include the check and any fallback. With fixed costs and no interference, averaging the two possible assignments gives the mean of D − 1.05 G over the selected items. This comparison says little about unseen items if the selected blocks are atypical. Normally the selector adds the observed difference to half its previous score and checks while the score is positive.

Later comparisons sample different offsets. When decisions agree, the interval can grow to 31 intervening batches or 127 single calls. When monitored cost changes by a factor above three in either direction, the selector makes one-item comparisons until four choices agree. Three consecutive monitored blocks ending in deferral trigger the same response. Single calls between probes omit the timer to save overhead. Fast changes can go unnoticed.

Pass `hints={context: ns}` to the constructor for an optional positive, finite estimate of direct cost per item. The first batch tries the guard. Checking continues if its measured time per item is below 95% of the estimate. After at most six further batches the ordinary comparisons take over. A poor estimate can hurt startup.

## Read the benchmark

The published figures use CPython 3.15.0 on macOS arm64. The table shows median nanoseconds per request over seven randomized rounds on fresh generated records. The first 192 requests per source form the first 1/16 of the stream, including selector construction. That is six batches of 32 or 192 single calls. Full time includes this prefix. Generation, grouping, precompiled patterns, lookup tables, diagnostics and validation are outside the timer. Hints are supplied constants in nanoseconds per item. Ratios use unrounded medians.

- **Direct** uses a compiled pattern on text, built-in sorting on tuples of integers or an early-exit scan on byte strings. Dates match a shape, with no calendar validation.
- **Always** tries the exact guard on every item. **Online** learns without hints. **Hint** and **bad_hint** use the two sets of estimates in `workloads.py`.
- **Pooled** hides device IDs. **frames_single** sends the same workload shape in lists of length one.

[Raw measurements](measurements.json) give the execution order, seeds, starting serial numbers and times for all 133 trials. Stream generation increments the serial before each record. Each method sees the same event positions for a given seed and different input values. `stats_mid_end` holds cumulative statistics per context at halfway and at the end. Fixed routes have no selector statistics. The reported guard percentage counts attempts, including deferrals.
