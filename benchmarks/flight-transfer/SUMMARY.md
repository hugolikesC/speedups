# Which duplicate reads are worth sharing?

A sales report requests 64 site summaries. In two matched workloads, joining concurrent requests removed exactly 24 SQL queries. In one it slowed the report down. In the other it made the report **2.32 times as fast as a two-worker pool**. The cost of those 24 queries made the difference.

## Same sites, different timing

Four waves of 16 requests each need a receipt count, units sold and revenue in cents. Two worker threads query identical in-memory SQLite snapshots. A large site has 8,192 receipts and a small one has four. No network or simulated waits are involved.

In the H series the same 16 sites appear four times each. The positions of large and small requests stay fixed. The number after H counts large queries avoided. In H0 all 24 avoided queries are small, saving 96 receipt rows. In H24 all are large, saving 196,608 rows. Each method finishes one wave before starting the next.

Times are median milliseconds for all four waves over seven shuffled rounds. Pool has two async workers. Submit queues the whole wave on the same two threads. Bulk groups by site before submitting. Join gives each caller its own `SingleFlight.get`. Batch calls `get_many` once per wave.

| Workload | Pool | Submit | Bulk | Join | Batch |
|---|---:|---:|---:|---:|---:|
| All unique | 9.706 | 8.993 | 9.104 | 11.002 | 12.420 |
| H0 | 9.715 | 9.063 | 8.708 | 10.129 | 10.892 |
| H4 | 9.779 | 9.034 | 8.497 | 9.533 | 9.917 |
| H8 | 9.751 | 8.985 | 6.667 | 8.177 | 8.769 |
| H24 | 9.730 | 9.130 | 3.111 | 4.191 | 4.639 |
| Both sizes repeat together | 9.916 | 9.052 | 2.511 | 3.308 | 3.348 |

**If the wave is known and keys repeat, try grouping first.** Bulk had a lower median than Join or Batch on every workload. Independent callers may have no way to assemble a wave. Joining in progress lets them share a read without waiting for a collector.

## When does it pay?

Use recent timings from comparable work. Estimate the cost of the reads that would disappear, then subtract the extra cost of coordinating callers. Count only repeats that overlap in time.

A pilot on separate sites put the effective costs at 282 microseconds per large read and 31 per small read, already including parallelism. With no simultaneous repeats, Join added 1.449 ms and Batch added 2.402 ms. At H4, the saved work is about 4 × 282 + 20 × 31 = 1,748 microseconds. This covers Join but falls short for Batch. The first tested points above the respective costs were H4 for Join and H8 for Batch. These also gave the first positive median savings against Pool when comparing methods within each round. Against Submit, both needed H8 in this run.

The weighted estimate got the direction right for both methods across ten workloads, or 20 of 20 comparisons against Pool. Reducing the large sites to 512 receipts cut that to 15 of 20. Always predicting a slowdown would score 14 of 20 there. These comparisons share baseline samples. At H24 in this smaller run Batch took 3.060 ms against 2.812 ms for Pool. Fixed overhead, uneven worker loads and noise matter near the crossover.

## What if callers arrive later?

In the 8,192-row `apart` workload each site appeared once per wave. Join started 64 reads. Using Batch with 60-second retention cut that to 16. It took 3.206 ms against 10.088 ms for Pool. A plain dictionary kept for the report took 2.501 ms. Only keep results while the data, permissions and query are interchangeable.

## Reproduce

On CPython 3.15.3 with SQLite 3.55.0, the larger run took 312 ms to build the ledger and warm the threads, plus 433 ms for calibration. These are separate from the table. Each trial includes scheduling and order restoration. All answers and physical call counts are checked.

~~~sh
python3 -B transfer.py --quick
python3 -B transfer.py --rows 8192 --repeat 7
python3 -B transfer.py --rows 512 --repeat 7
~~~

Run here with Python 3.10 or newer. See the [method](README.md), [large run](large.json) and [smaller run](small.json).