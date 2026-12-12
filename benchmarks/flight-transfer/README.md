# Sharing local SQL reads across bursts

Run these commands from this directory in the repository with Python 3.10 or newer and its standard SQLite module. No service or data download is needed.

~~~sh
python3 -B check.py
python3 -B transfer.py --quick
python3 -B transfer.py --rows 8192 --repeat 7
python3 -B transfer.py --rows 512 --repeat 7
~~~

See the [summary](SUMMARY.md) and the recorded [8,192-row](large.json), [512-row](small.json) and [repeat](repeat.json) runs. The checker recomputes the statistics from those files, using an independent load-difference calculation for two workers. Quick mode runs every method on all workloads with one measured round at 512 rows. Add `--json` to a benchmark command for all samples and estimates.

## What repeats?

A report requests receipt count, units and revenue in cents by site. The SQL statement reads an indexed range in an immutable SQLite ledger. Even site IDs identify large sites and odd IDs identify four-receipt sites. The answer is an immutable tuple. Every method uses the same two warm executor threads, each with its own identical read-only in-memory snapshot. A site ID alone works because one snapshot and one query apply throughout a trial.

Four waves of 16 requests arrive in order. The next wave starts after the previous one completes. Every wave contains eight requests of each size in the same shuffled positions across workloads. Each method works on the current wave without looking ahead. There are no simulated waits.

| Workload | Total requests | Reads after grouping each wave | Reads if retained |
|---|---:|---:|---:|
| unique | 64 | 64 | 64 |
| apart | 64 | 64 | 16 |
| H0 to H24 | 64 | 40 | 16 |
| both | 64 | 16 | 16 |

Except for `unique`, the same 16 sites occur four times each. In the H series, the number after H counts the large queries eliminated by grouping. The remaining savings out of 24 are small queries. The script rotates site IDs in groups of four to vary the concentration of duplicates while preserving the total demand for each site.

## Comparisons

| Method | Work dispatched |
|---|---|
| pool | Two async workers, at most two outstanding SQL requests |
| submit | Queue the current wave immediately on the same two threads |
| group | Group by key within a wave, then use pool |
| bulk | Group by key within a wave, then use submit |
| join | One simultaneous `SingleFlight.get` caller per request |
| batch | `SingleFlight.get_many` on each wave |
| memo | As group, keeping completed values through the four waves |
| ttl | As batch, with a 60-second lifetime and 96 slots |

Only memo and ttl retain completed answers between waves. The reuse tables start empty in each trial. The finite waves fit the cache. The script verifies the expected hits. This experiment does not measure expiry, eviction or invalidation. Plain grouping needs the entire current wave. Joining can serve independent callers without a collector. The eager submission baselines can queue up to 16 futures and the bounded pool keeps just two outstanding.

## Measurements and checks

The timer covers scheduling, grouping, ordered output, SQL execution and recording each physical site ID. It includes constructing and closing each sharing pool and reading its counters. Setup builds the ledger, copies it to both workers and warms both connections. Setup and calibration are reported separately. Timing excludes request generation and answer checks. Each combination gets one untimed warm-up. The script shuffles workload order each round and method order within each workload.

Every trial compares all 64 answers with a closed-form calculation. Four consecutive receipts sell 1, 2, 3 and 4 units at the same price. Each subsequent group costs one cent more per unit. With `m` groups at site `k`, revenue is `10 × (m × (100 + 3k) + m × (m − 1) / 2)` cents. Independent per-thread logs confirm the exact multiset of SQL calls. Starts, joins, batch duplicates, completed hits, failures, active tasks and retained slots are checked for every sharing method.

## Reading the data

`samples_us` stores four-wave wall times in microseconds, aligned by round. `median_net_us` takes the median of paired differences from pool. Positive values mean time saved. `wins` counts faster rounds. Each `sql_calls` pair lists large then small reads.

Repeating the 8,192-row command gave a 2.30× ratio of pool time to join time at H24, close to the original 2.32×. H4 was marginal. Join beat pool in four of seven rounds with a median paired saving of 54 microseconds. Subtracting the two separate medians instead gives a loss of 50 microseconds. Near this boundary, measure again before acting on a small difference.

The pilot uses separate sites. Each effective price is the median time for 64 same-size queries divided by 64, including concurrent execution. The penalty for each sharing method is its median paired overhead on mixed waves with no simultaneous duplicates. `weighted_net_us` multiplies each avoided query count by its price, adds the savings and subtracts that penalty. `lane_net_us` instead schedules each simulated query on the less busy of two workers using twice its price, preserving first occurrence order. It subtracts the same penalty from the estimated difference in completion times.

Both estimates are diagnostics for join and batch against pool. They assume recent comparable costs and known size classes. They do not predict retention gains. Queue order, fixed costs and load variation matter near the crossover. All methods are measured regardless of the estimates. No automatic selector or estimation pass runs inside the timed request path.
