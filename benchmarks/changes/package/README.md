# Supplemental cold-stream comparison of TrackedMap

How much of the reduction in callback work survives the checks, lifetime handling and capacity limits of the public mapper? This follow-up uses the same inputs, seeds and complete-stream timing protocol as the [edit-tracking study](../PLAN.md). It is a separate six-method comparison. Use results from the same run for each ratio.

| Method | Policy |
| --- | --- |
| `direct` | Evaluate each requested occurrence |
| `flush` | Discard all saved results on any effective edit |
| `validate` | Recheck the last observed values at each request |
| `indexed` | Original unbounded reverse dependency index |
| `tracked` | Public `TrackedMap(fn, initial)` with defaults of 4,096 results and 65,536 links |
| `bounded` | The same public class with 64 results and 256 links |

The smaller cache was fixed before running application inputs. At full entry capacity it provides an average of four dependency links per result. An oversized read set can bypass admission. Under some patterns this protects smaller entries from eviction. Comparing these limits alone cannot identify an optimal setting. Neither is a bound on memory in bytes.

## Reproduce

Use Python 3.10+ and the standard library. Run from this directory in the pinned source checkout. `check_package.py` uses generated smoke data only. `--stage streams` selects the twelve application streams. Substitute `--stage source` in both measurement commands to run the two additional source cases separately.

```sh
export PYTHONHASHSEED=280173
python3 -B check_package.py
python3 -B compare.py --stage streams > first.json
python3 -B compare.py --stage streams --repeat > second.json
python3 -B compare.py --verify first.json second.json --replay > pooled.json
```

The two seeds are 399989 and 771217. `--verify` also accepts one file. The optional `--replay` repeats untimed correctness and counter passes with the recorded Python version and hash seed. Omit it to verify pinned sources, observations, round order, accounting and arithmetic alone. The verifier rejects repeated seeds and mixing stages, interpreter versions or platform labels. A source workload can vary across interpreters. `--smoke` replaces application workloads with short generated examples, including forced evictions and an oversized record.

## What a report measures

Both package methods use `from speedups import TrackedMap` in the checkout and call `.stream(iter(frames))`. Every invocation starts with a new instance. The timer includes construction, input checks, all cache maintenance, edits and creation and collection of every output list. Imports, data generation, correctness checks and counter instrumentation are outside the timed region.

The original harness runs two warm-up rounds and twelve measured rounds for each case. Each method appears twice in each position. Each ordered pair occurs twice as immediate neighbors within rounds. The raw report stores order and elapsed nanoseconds per round. `median_ns_x2` and `total_ns_x2` are doubled to keep half nanoseconds exact. Speed ratios divide each comparison time by the tested method's time. Values above one favor the tested method. The best control may differ by stream. The geometric mean weights every stream and seed equally. The ratio of totals uses summed case medians. The same application on two seeds is related evidence.

`work` holds callback invocations and reads inside those invocations. It excludes validation lookups and bookkeeping. `stats` records each package instance's cumulative counters and final live sizes in a separate replay. Every successful request is either a hit or an evaluation. Subtracting uncached results, invalidations and evictions from evaluations gives final entries. Reducing evaluations can still increase runtime.

`frozen.json` pins the public implementation, export module, original protocol, controls, adapter and scoring code. Application stages additionally check the original workload manifests before loading any cases. A digest covers raw observations, including all timings. Replaying validates typed answers and exact work counts. These checks can detect inconsistent records but cannot authenticate a clock reading or independently prove machine conditions.

## Read the observations

The [reconstructed comparison](RESULTS.md) covers three Python versions,
including every stream, raw timing links and the observed cache counts.
Rebuild it offline with `python3 -B report.py`. The default cache helped on
import destinations but added overhead across the twelve mixed streams.
On Python 3.15.3 the small cache evicted 55,538 entries across both seeds of
those streams. The default had no capacity evictions. The small cache was
slower overall. See the [memory audit](../retest/O/README.md) and [usage guide](../../../docs/tracked.md).
