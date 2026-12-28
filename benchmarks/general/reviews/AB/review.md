# Ordered reuse when the changes repeat

**Verdict — a niche discovery optimization.** Caching the preceding
immutable map can avoid substantial work. The additional advantage of
skipping 16 positions after a miss is fewer identity tests on cold jobs
and long changed spans. On a fixed periodic update it found just 225 of
1920 available hits. No incorrect replies were observed.

## Transfer and competitor

A warehouse prepares one pick ticket per aisle. Each page contains 12
ordered SKU and quantity pairs. The plan gives case sizes. The pure build
returns the aisle ordinal and a tuple of SKU, case count and remainder for
each line. Duplicate SKUs remain separate. Inputs, plans and replies are
immutable. An aisle can share a previous result only with the same plan
and page at the same position. No edit hints go to the engines.

The independent dense baseline checks all comparable positions once,
streaming old answers or new builds into the output without a run list.
It shares the old answer on an identical root or a fully matching repack.
Direct builds every ticket. The stride column below uses the reviewed
implementation itself. Every comparison checks complete ordered outputs.

Each trace has 17 jobs of 128 pages, including initial construction.
Direct always builds 2176 tickets and visits 26112 lines. Entries give
**builds / page identity tests**. Multiply builds by 12 for line visits
and line result triples. Fresh counts include the initial 128 pages.

| Trace | Fresh | Dense | Stride 16 | Backoff | Stride run pairs | Backoff gap updates |
|---|---:|---:|---:|---:|---:|---:|
| Stripe | 256 | 256 / 2048 | 1951 / 353 | 256 / 2048 | 15 | 240 |
| Scattered | 503 | 503 / 2048 | 1433 / 928 | 503 / 2048 | 97 | 731 |
| Burst | 512 | 512 / 2048 | 512 / 1781 | 512 / 1920 | 64 | 240 |
| Cold | 2176 | 2176 / 2048 | 2176 / 128 | 2176 / 192 | 0 | 176 |
| Mixed | 1216 | 1216 / 2048 | 2056 / 248 | 1216 / 1120 | 8 | 208 |
| Head | 496 | 496 / 2048 | 1951 / 368 | 2176 / 192 | 15 | 176 |

All methods receive 17 supplied input tuples with 2176 slots and emit
2176 answer slots. Each cache reads 2176 minus its builds from old answers.
Per trace it checks availability 17 times, plan and root identity 16 times
each, saves 17 triples, and replaces 16 old ones. One complete input and
output plus the plan remain pinned between jobs. Two versions can coexist
during assembly. Release cost depends on ownership. Direct retains nothing.
Stride advances its phase 16 times. Backoff initializes one gap per changed
job and counts later growth attempts and resets. The burst row includes
128 backward probes in its identity tests. Other backoff rows have none.
Test-only saved outputs and meters are excluded from algorithm storage.

## A fixed pattern defeats rotating starts

For stride B ≥ 2 and N = qB pages, replace positions 0, B, 2B, … every time.
The mask never changes with the phase. Starting at zero finds only misses.
Every other start recovers the first B − 1 unchanged pages, then the next
failure puts all further probes on changed positions. Over B transitions
there are (B − 1)² hits and N + (B − 1)² tests. Dense obtains Bq(B − 1)
hits. The fraction recovered is (B − 1)/N, approaching zero at fixed B.
All unchanged runs are shorter than B, consistent with the stated guarantee.

This matters beyond perfect alignment. Scattered refreshes positions
where (17i + 5j) mod 11 is below 2 for job j starting at 1. Stride saves
1120 probes against dense but rebuilds 930 extra tickets (11160 lines).
On bursts of six fresh pages at the start of every 32, stride instead
finds all hits and saves 267 probes against dense, at a cost of 64 run
pairs. Cold changes every page and direct avoids all discovery overhead.

## Improvement and its limit

After a failure, try steps 1, 2, 4, 8, 16, then stay at 16. Reset after
a match. A probe landing on an unchanged page extends left only through
unresolved positions. Emit the unmatched prefix by building, then emit
confirmed matches in order. On failure, build all pending positions
through that failure. Unexamined positions are always rebuilt. This
streams with constant auxiliary indices. When no two changes are adjacent,
it finds every reusable position. No probe crosses an already resolved
boundary during backward recovery.

Mixed uses eight cold transitions followed by eight stripes. Backoff
matches dense builds with 928 fewer tests and 208 gap updates. Against
stride it spends 872 extra probes to avoid 840 builds (10080 line visits).
The trade pays if the avoided builds and run bookkeeping cover those
probes, gap handling and extra old-answer reads. Counts cannot establish
elapsed time.

Backoff has its own blind spot. Head refreshes the first 16 pages and
the last page of every subsequent 16. The probes 0, 1, 3, 7, 15, 31, …
always miss. It forfeits all 1680 hits. Prefer dense when a missed build
is expensive or changes are fragmented. Prefer direct if sharing is rare
or retaining a predecessor costs too much.

## Replay

Run `python3 -B independent.py` for direct, dense and backoff. To include
the reviewed implementation, run `python3 -B - --target < path/to/independent.py`
from the directory containing its `experiment.py`. The checks cover all
511 masks through eight pages, 11 stateful requests per method, ordered
unique build positions, and saved replies after engine destruction. Target
mode also verifies the periodic formulas for 28 width and length pairs.
