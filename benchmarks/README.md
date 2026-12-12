# Reproduce the measurements

Run these from a source checkout. Each script prints JSON. Timing differences between separate sessions can reflect changing system load. Use paired comparisons to isolate code changes. No external services or private data are involved.

| Workload | Command | Recorded data |
|---|---|---|
| Choose between direct execution and reuse | `python3 -B benchmarks/adaptive.py` | [Eleven workloads](adaptive.json) |
| Simultaneous reads of compressed blocks | `python3 -B benchmarks/flight.py` | [Updated paths](flight-v04.json) · [Original](flight.json) |
| Percentiles on arbitrary windows | `python3 -B benchmarks/ranges.py --numpy` | [Updated paths](ranges-v04.json) · [Original](ranges.json) |
| Utilization from overlapping intervals | `python3 -B benchmarks/intervals.py --time-direct` | [Original interval index](intervals.json) |
| Setup cost versus number of queries | `python3 -B benchmarks/interval_grid.py` | [Original query grid](interval_grid.json) |
| Compare two versions back to back | `python3 -B benchmarks/paired.py --suites batch array interval` | [Raw paired trials](paired.json) |

The array suite and `--numpy` require NumPy 2 or later. Without it, omit `--numpy` and run the paired test with `--suites batch interval`. The paired script needs the project’s full Git history available locally. It reads four Python files from [the 0.3 package](https://github.com/hugolikesC/speedups/commit/e7dd54373c064dab8bb6f0b7bb8fb467cc8fe484), verifies their SHA-256 hashes, then imports them from a temporary directory. It never fetches code.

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
