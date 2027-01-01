# Reproduce the measurements

Run these from a source checkout. The tables below link to raw measurements. Several scripts use `--json` to emit data. Timing differences between separate sessions can reflect changing system load. Use paired comparisons to isolate code changes. No external services or private data are involved.

For a saved check under `batched-cache` or `changes` that pins the original package, insert `tools/historical.py` between the Python flags and script path. The [replay guide](archive/README.md) explains the source check and the temporary copy. The full verifier handles it automatically.

The [prototype archive](SOURCE-NOTES.md) includes source files, the scope of their checks and a command to reproduce the cross-checks.

## Complete accelerator

The [accelerator results guide](accelerator/INDEX.md) brings together whole-program comparisons, integer pipelines, editing workloads, automatic choices and the commands for checking the evidence offline.

The [accelerator benchmark](accelerator/README.md) compares the same composed program with direct evaluation, per-frame grouping, cross-frame caching and an application-specific method. All 99 applications have an ordinary and an adverse stream. The [frozen plan](accelerator/PLAN.md) specifies admission, exact comparisons, what the timers include and how a win is counted.

## Editing experiments

The [splice trial](splices/PLAN.md) tests complete summaries after variable-length byte edits. The [finite-state trial](automata/PLAN.md) asks how much of this work a scanner can do automatically.

## Testing broad optimizations

The [general optimization collection](general/README.md) pairs demonstrations with direct and stronger baselines. See [independent checks](general/reviews/README.md), the [selection rule](general/PLAN.md), and two follow-up comparisons for [conditional memoization](general/learned/RESULTS.md) and [index admission](general/promotion/RESULTS.md). The timing records report local runs on a single shared arm64 Mac. The project serializes timed experiments, while other applications and system work can still affect the durations.

## Completed comparisons

| Workload | Command | Recorded data |
|---|---|---|
| Three families served by one evaluator | `python3 -B benchmarks/intervals/compare.py --report` | [Direct, simple and selected methods](intervals/RESULTS.md) |
| Live top k, repeated actions and range minima | [Shared commands](BULK.md) | [Rankings](sets/README.md) · [Runs](runs/README.md) · [Minima](lookups/README.md) |
| Shared transformations on edited pieces | `python3 -B benchmarks/shared/tables.py` | [Fused and cache controls](shared/RESULTS.md) |
| Automatic finite-state editing | `python3 -B benchmarks/automata/tables.py` | [Times and work](automata/RESULTS.md) |
| Complete file snapshots | `python3 -B benchmarks/revisions/tables.py` | [Shifted and positional blocks](revisions/RESULTS.md) |
| Repeating edits in fresh processes | `python3 -B benchmarks/splices/repeat/tables.py` | [Six workers per interpreter](splices/repeat/RESULTS.md) |
| Variable-length edits | `python3 -B benchmarks/splices/tables.py` | [Complete comparison](splices/RESULTS.md) · [File histories](splices/project/README.md) |
| Wider conditional queries | `python3 -B benchmarks/requests/native/wide/tables.py` | [Timing and calls](requests/native/wide/RESULTS.md) · [Resident memory](requests/native/wide/resident/RESULTS.md) |
| Handle long strings and escapes | `python3 -B benchmarks/objects/next/tables.py` | [Complete comparison](objects/next/RESULTS.md) · [18-process repeat](objects/next/repeat/RESULTS.md) |
| Encode changing dictionaries as UTF-8 | `python3 -B benchmarks/objects/tables.py` | [New applications and project exports](objects/README.md) |
| Compare fresh and warm dictionary inputs | `python3 -B benchmarks/objects/repeat/tables.py` | [16 processes](objects/repeat/RESULTS.md) |
| Load a checked extension on process startup | `python3 -B benchmarks/requests/native/startup/load/tables.py` | [Stable file and new copies](requests/native/startup/load/RESULTS.md) |
| Compare eager and deferred imports | `python3 -B benchmarks/imports/trial.py --report benchmarks/imports/py313.json benchmarks/imports/py315.json` | [Fresh Python processes](imports/RESULTS.md) |
| Encode fixed labels after changing the C writer | `python3 -B benchmarks/pipeline/accelerated/next/tables.py` | [44 new streams](pipeline/accelerated/next/README.md) |
| Produce exactly the same bytes with two external libraries | `python3 -B benchmarks/pipeline/accelerated/libraries/tables.py` | [Compatible streams and exclusions](pipeline/accelerated/libraries/RESULTS.md) |
| Compare native calculation engines | `python3 -B benchmarks/requests/native/tables.py` | [50 streams](requests/native/README.md) and [traced memory](requests/native/memory/RESULTS.md) |
| Check stronger Python query controls | `python3 -B benchmarks/requests/transfer/tables.py` | [Controls and specialists](requests/transfer/RESULTS.md) |
| Evaluate nested questions as inputs change | `python3 -B benchmarks/requests/tables.py` | [Six families](requests/README.md) |
| Check the native writer against application specialists | `python3 -B benchmarks/pipeline/accelerated/tables.py` | [44 new streams](pipeline/accelerated/RESULTS.md) · [Fresh processes](pipeline/accelerated/startup/RESULTS.md) |
| Format complete reports after calculations | `python3 -B benchmarks/pipeline/tables.py --replay` | [Eleven applications](pipeline/README.md) · [Package](pipeline/package/RESULTS.md) |
| Recalculate a fixed graph after edits | `python3 -B benchmarks/graph-edits/tables.py` | [Selection and transfer](graph-edits/README.md) |
| Return complete documents using IDs and edits | `python3 -B benchmarks/record-output/tables.py` | [Selection and transfer](record-output/README.md) |
| Choose between direct execution and reuse | `python3 -B benchmarks/adaptive.py` | [Eleven workloads](adaptive.json) |
| Independently designed input distributions | `python3 -B benchmarks/automap_holdout.py` | [First results](holdout-v04.json) |
| Sealed test of version 0.6 | `python3 -B benchmarks/holdout2/audit.py` | [Report](holdout2/REPORT.md) · [Raw timings](holdout2/result.json) |
| Select and test a method on new workloads | `python3 -B benchmarks/universal/evidence.py` | [Results](universal/RESULTS.md) · [Summary](universal/SUMMARY.md) |
| Choose between grouping and no grouping from a sample | `python3 -B benchmarks/sampling/check.py` | [Model and proofs](sampling/README.md) · [Optimal probe prices](sampling/review/README.md) |
| Stress test E and F | `python3 -B benchmarks/map-stress/bench.py --report benchmarks/map-stress/results-315.json` | [Losses and gains](map-stress/SUMMARY.md) · [Tests](map-stress/README.md) |
| Race equivalent one-shot algorithms | `python3 -B benchmarks/race/measure.py` | [Work bound](race/README.md) · [Timings](race/python-315.json) |
| Check adversarial order and expensive dictionary keys | `python3 -B benchmarks/map-limits/limits.py speedups/adaptive.py --trials 0` | [Limits](map-limits/REPORT.md) · [Timings](map-limits/timings.json) |
| Avoid hashing very large items | `python3 -B benchmarks/map-guard/bench.py --trials 7` | [Guarded mapping](map-guard/SUMMARY.md) · [Timings](map-guard/timings-315.json) |
| Schedule by elapsed time | `python3 -B benchmarks/independent-races/compare.py --known` | [Time accounting](independent-races/README.md) · [Raw measurements](independent-races/known.json) |
| Race on 27 unfamiliar requests | `python3 -B benchmarks/independent-races/compare.py` | [Two runs](independent-races/RESULTS.md) · [Analysis](independent-races/SUMMARY.md) |
| Delay index setup across datasets | `python3 -B benchmarks/queries/groups.py --json` | [Timing grid](queries/mixed.json) · [Proof](queries/README.md) |
| Simultaneous reads of compressed blocks | `python3 -B benchmarks/flight.py` | [Updated paths](flight-v04.json) · [Original](flight.json) |
| Compare local SQL reads of different costs | `python3 -B benchmarks/flight-transfer/check.py` | [Transfer test](flight-transfer/README.md) · [Summary](flight-transfer/SUMMARY.md) |
| Percentiles on arbitrary windows | `python3 -B benchmarks/ranges.py --numpy` | [Updated paths](ranges-v04.json) · [Original](ranges.json) |
| Utilization from overlapping intervals | `python3 -B benchmarks/intervals.py --time-direct` | [Original interval index](intervals.json) |
| Setup cost versus number of queries | `python3 -B benchmarks/interval_grid.py` | [Original query grid](interval_grid.json) |
| Reuse answers within a batch | `python3 -B benchmarks/batched-cache/report.py` | [Ten methods](batched-cache/README.md) · [Certified bounds](batched-cache/BOUNDS.md) · [Release fix](batched-cache/package/RESULTS.md) |
| Test compiled batch loops | `python3 -B benchmarks/batched-cache/native/report.py` | [Methods](batched-cache/native/README.md) · [Comparison](batched-cache/native/RESULTS.md) · [Sensitivity](batched-cache/native/sensitivity/RESULTS.md) |
| Test against a larger cache | `python3 -B benchmarks/batched-cache/native/confirmation/report.py` | [24 new tasks](batched-cache/native/confirmation/SUMMARY.md) · [All controls](batched-cache/native/confirmation/RESULTS.md) · [Memory](batched-cache/native/confirmation/MEMORY.md) |
| Repair a cache after small overflows | `python3 -B benchmarks/batched-cache/native/stress/report.py` | [Stress study](batched-cache/native/stress/SUMMARY.md) · [Results](batched-cache/native/stress/RESULTS.md) |
| Group a 17-ID cycle | `python3 -B benchmarks/batched-cache/cycle/report.py` | [Methods](batched-cache/cycle/README.md) · [Eight widths](batched-cache/cycle/WIDTH.md) · [Memory](batched-cache/O/README.md) |
| Set cache limits after edits | `python3 -B benchmarks/changes/package/report.py` | [Default and small caches](changes/package/RESULTS.md) · [API](../docs/tracked.md) |
| Check the installed validator | `python3 -B benchmarks/changes/validated/report.py` | [Five methods on four suites](changes/validated/README.md) |
| Look ahead before eviction | `python3 -B benchmarks/changes/retest/clocks/report.py` | [Paired times](changes/retest/clocks/README.md) · [Calls](changes/retest/lookahead/README.md) · [Weighted work](changes/retest/weighted/CHARGES.md) |
| Retest reuse after edits | `python3 -B benchmarks/changes/retest/report.py` | [Twelve methods](changes/retest/RESULTS.md) · [Failed primary](changes/retest/SUMMARY.md) · [Cache size](changes/retest/budget/README.md) |
| Reuse answers after edits | `python3 -B benchmarks/changes/report.py` | [Eight methods](changes/RESULTS.md) · [Summary](changes/SUMMARY.md) · [Later failure](changes/README.md#later-failure-of-e) |
| Compare a locked batch policy with seven fixed methods | `python3 -B benchmarks/confirmation/report.py` | [Three Python versions](confirmation/RESULTS.md) · [Summary](confirmation/SUMMARY.md) |
| Match the filter loop before reordering | `python3 -B benchmarks/filter-order/matched/report.py` | [Twelve fixed loops](filter-order/matched/RESULTS.md) |
| Order three Boolean checks | `python3 -B benchmarks/filter-order/report.py` | [All rotations](filter-order/RESULTS.md) · [Summary](filter-order/SUMMARY.md) |
| Search under uncertain costs | `python3 -B benchmarks/weighted-search/uncertain/archive.py` | [Thirty certified optima](weighted-search/uncertain/README.md) |
| Bound work across eight file priorities | `python3 -B benchmarks/weighted-search/report.py` | [Results](weighted-search/RESULTS.md) · [Frozen plan](weighted-search/plan.json) |
| Choose a time-window index as requests arrive | `python3 -B benchmarks/interval-transfer/check.py` | [Summary](interval-transfer/SUMMARY.md) · [Measurements](interval-transfer/sample.csv) |
| Compare two versions back to back | `python3 -B benchmarks/paired.py --suites batch array interval` | [Raw paired trials](paired.json) |

The array suite and `--numpy` require NumPy 2 or later. Without it, omit `--numpy` and run the paired test with `--suites batch interval`. The paired script needs the project’s full Git history available locally. It reads four Python files from [the 0.3 package](https://github.com/hugolikesC/speedups/commit/e7dd54373c064dab8bb6f0b7bb8fb467cc8fe484), verifies their SHA-256 hashes, then imports them from a temporary directory. It never fetches code.

## A separate test of automatic reuse

The 0.4 [automatic mapper](../speedups/adaptive.py) was fixed before the independent [ten-case test](automap_holdout.py) was run. The second experiment included seven different functions, fresh string and byte objects, two warmup rounds, eleven timed trials and separate checks on the number of function calls. These conditions differ from the original benchmark.

The initial selector beat direct mapping on three workloads and the best fixed method on one. For hot receipts the medians were 204 µs for the selector, 257 µs for grouping and 5,055 µs for direct evaluation. The selector skipped 3,040 of 3,072 evaluations. It also missed the repeated tail of a title workload, taking 4,957 µs against 2,188 µs for grouping. A batch of eleven color conversions took 3.12 µs against 0.50 µs directly. There is no speed guarantee for an arbitrary function.

A [second run](holdout-v04-alt.json) changed the key order and hash seed. The initial selector won five of ten comparisons against direct mapping and two against the best fixed method. It still missed repeated dates, the shifted title distribution and mixed sorting keys.

Run `python3 -B benchmarks/automap_holdout.py --report benchmarks/holdout-v04.json` to see the complete recorded table. Future changes informed by this test turn it into a regression fixture. Independent evidence for those changes requires different inputs.

### Version 0.6 test plan

The [revised selector](../docs/adaptive.md) uses up to 512 extra keys to estimate the benefit of reuse. The earlier tests now serve as regression cases. A separate contributor designed the next test without seeing the revised implementation. The following SHA-256 digests fix both artifacts before running the new test.

| Artifact | SHA-256 |
|---|---|
| Version 0.6 `speedups/adaptive.py` | `fe0fd5bfb073bf3119f23a4026b015fd6fd5195b2841aacc07287d8a1c378da5` |
| Independent test | `11c82dc1325f03c2888d092b6e465512eb3ecba2772167a01043b1e5bdce07ab` |

Report each case against both plain execution and the fastest fixed alternative. Include startup and work performed by the chooser, check answers, keep losses, and report the sample sizes. This is an internal test using generated data. Timing differences of a few percent can reflect noise.

The [sealed results](holdout2/REPORT.md) cover 920 measured batches. The revised policy beat direct mapping on 6 of 11 workloads. It beat the fastest fixed alternative on one by 1.3%. A [wider comparison](universal/README.md) separates selection and final evaluation.

## What changed between the two selectors?

The [paired script](mapper_pair.py) uses two SHA-256 verified files from local Git history. Each method sees fresh inputs. The order reverses within blocks of two trials. We discarded two warmups and kept [16 paired measurements](mapper_pair.json). These workloads informed the revision, so they measure a change on familiar cases. The [sealed test](holdout2/REPORT.md) measures transfer.

~~~sh
PYTHONHASHSEED=1623 python3 -B benchmarks/mapper_pair.py
~~~

| Workload | Earlier µs | Revised µs | Earlier / revised | Faster pairs |
|---|---:|---:|---:|---:|
| tiny-palette | 2.94 | 2.17 | 1.356× | 15/16 |
| hot-palette | 159.48 | 158.50 | 1.006× | 13/16 |
| unique-durations | 402.56 | 411.00 | 0.979× | 7/16 |
| mixed-dates | 1,140.92 | 568.60 | 2.007× | 16/16 |
| stems-hot-to-unique | 1,012.35 | 1,023.08 | 0.990× | 8/16 |
| titles-unique-to-hot | 4,691.46 | 2,155.46 | 2.177× | 16/16 |
| hot-receipts | 186.69 | 195.08 | 0.957× | 3/16 |
| unique-receipts | 5,152.29 | 4,829.62 | 1.067× | 15/16 |
| receipt-waves | 2,704.77 | 2,717.83 | 0.995× | 10/16 |
| mixed-sort | 4,350.02 | 4,286.12 | 1.015× | 8/16 |

On mixed dates the median saved calls rose from eight to 4,512. The shifted title batch went from zero to 4,080. On hot receipts both versions already skipped 3,040 of 3,072 calls. Extra sampling cost time there. Timed decisions can fluctuate even for identical input.

## What the paired run found

Both implementations received identical requests. Their order was randomized within each of nine pairs after warming up. The tables below give ratios of medians. The JSON also includes the median of the individual ratios, the count of positive pairs and every sample.

| Case | Previous ms | Updated ms | Ratio | Faster pairs |
|---|---:|---:|---:|---:|
| Cold list of 100,000 keys | 16.070 | 11.080 | 1.45× | 9/9 |
| Warm list of 100,000 keys | 9.448 | 5.272 | 1.79× | 9/9 |
| Cold generator of fresh equal keys | 28.646 | 25.050 | 1.14× | 9/9 |
| Single rank through array API | 0.139 | 0.004 | 34.88× | 9/9 |
| 256 ranks on a built array index | 0.169 | 0.171 | 0.99× | 4/9 |
| Build and query mixed observations | 4.426 | 2.987 | 1.48× | 9/9 |
| Build and query sorted observations | 1.513 | 1.549 | 0.98× | 2/9 |
| 256 wide windows on a built booking index | 0.443 | 0.313 | 1.42× | 9/9 |
| Build and query short booking windows | 7.735 | 8.105 | 0.95× | 2/9 |

The large improvement for one rank removes vector setup by routing short arrays through the existing scalar operation. A direct scalar call was already cheap. The booking index now skips scans of any boundary fragment whose complete block cannot exceed the current maximum. Setup dominates many one-off workloads.

For a cold list, peak traced Python allocations fell from 4,521,196 to 1,644,936 bytes. These were separate memory measurements using `tracemalloc`. The new batch implementation stores results by key for materialized inputs. For generators it stores one integer ordinal per distinct key and reuses those ordinals in encounter order. This avoids retaining every newly constructed copy of a repeated key.

The original [reports](../reports/README.md) keep their original measurements so revisions can be compared over time. None of the timings are guaranteed on a different host.
