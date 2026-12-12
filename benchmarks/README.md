# Reproduce the measurements

Run these from a source checkout. The tables below link to raw measurements. Several scripts use `--json` to emit data. Timing differences between separate sessions can reflect changing system load. Use paired comparisons to isolate code changes. No external services or private data are involved.

| Workload | Command | Recorded data |
|---|---|---|
| Choose between direct execution and reuse | `python3 -B benchmarks/adaptive.py` | [Eleven workloads](adaptive.json) |
| Independently designed input distributions | `python3 -B benchmarks/automap_holdout.py` | [First results](holdout-v04.json) |
| Sealed test of version 0.6 | `python3 -B benchmarks/holdout2/audit.py` | [Report](holdout2/REPORT.md) · [Raw timings](holdout2/result.json) |
| Delay index setup across datasets | `python3 -B benchmarks/queries/groups.py --json` | [Timing grid](queries/mixed.json) · [Proof](queries/README.md) |
| Simultaneous reads of compressed blocks | `python3 -B benchmarks/flight.py` | [Updated paths](flight-v04.json) · [Original](flight.json) |
| Percentiles on arbitrary windows | `python3 -B benchmarks/ranges.py --numpy` | [Updated paths](ranges-v04.json) · [Original](ranges.json) |
| Utilization from overlapping intervals | `python3 -B benchmarks/intervals.py --time-direct` | [Original interval index](intervals.json) |
| Setup cost versus number of queries | `python3 -B benchmarks/interval_grid.py` | [Original query grid](interval_grid.json) |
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
