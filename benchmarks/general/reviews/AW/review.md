# Transfer test for shared threshold queries

**This is a niche optimization.** A small integer cost range lets a
counting index avoid repeated group discovery. In all six runs it read
exactly as many input flags as the original sweep and did no sorting.
A progressive variant reduced flag reads on four runs, at the cost of
more comparisons and state changes. I would use it when individual flags
are costly to obtain. A tuple already resident in memory makes the eager
index a strong choice because it can use `tuple.count` for each row.

## New application and competitors

A build dashboard lists builds newest first. Each has M binary test-suite
statuses. A failure costs one. Each viewer wants the first K build IDs with
at most C failures. The input is N nonempty, immutable, equal-width rows of
plain zeros and ones, N and M positive. Each visible batch is a tuple of
integer pairs `(C, K)` with 0 <= C < M and K >= 0. Replies are tuples of
ID tuples, preserving input order, repeated requests and short results.

* **Sweep** specializes the original method. All active caps split the
  initial interval [0, M], so it goes directly to a cached full row count.
  It consolidates equal caps, sorts live groups and unlinks full groups.
* **Index** counts every row once into one ID mask per failure count.
  Prefix OR makes each mask the exact set under its cap. Extract the
  lowest remaining set bit on demand and save decoded IDs for reuse.
  No cap sort, binary search or repeated decoding is needed.
* **Cursor** retains a scan position and an answer prefix per cap. It
  shares progressive evidence about each row between caps.
* **Mask** replaces cursor positions with masks of still possible,
  unconsumed rows. It starts without reading any flags.

## Improvement and limits of the previous proof

When partial costs are available, keep a shrinking interval per row.
Initially [lo, hi] is [0, M]. Reading a failure raises lo by one and
reading a pass lowers hi by one. Stop immediately when lo > C or hi <= C.
The next unread position is M minus the interval width.

A mask bit is set at cap C exactly when lo <= C and the row has not yet
been emitted at C. Every failure clears that row at just the old lo.
That cap cannot already have consumed the row, since consumption required
hi <= C and further failures would then be impossible at lo = C. A pass
invalidates no candidate. On acceptance clear the emitted bit at C.
Taking the lowest remaining bit therefore preserves source order.

The earlier exact-call argument assumed an indivisible cost oracle. Here a
row can be decided without ever learning its sum. With sequential prefix
access and unrestricted unseen bits, the first sufficient prefix for a
live cap ends at failure C+1 or pass M-C. Before that, appending all ones
versus all zeros changes that row's inclusion. Thus the longest such
prefix per visited row is necessary and sufficient across requests.
The independent oracle checks its sum against both progressive methods.
Random access with extra promises can defeat this bound. For example,
if the edge generator's count of 31 failures in positions 0–62 were
contractual, the last bit alone would give the exact cost. The algorithms
receive no such promise.

## Evidence

Run `python3 -B independent.py` with Python 3.10+. Each family has 64
builds of 64 statuses and five successive batches of 32 viewers. Mixed
draws different per-build failure rates. Storm models widespread failures.
Both use caps 0–7 and quotas 0–16. Edge permutes 31 failures among the
first 63 positions, varies the last flag and includes a cap-31 request for
64 results in every batch, plus viewers spread across all 64 caps.

| Family and seed | Output IDs | Flags per progressive method / 4,096 | Candidate probes index / cursor / mask | Index / mask writes |
|---|---:|---:|---:|---:|
| Mixed 29 | 1,231 | 2,469 | 116 / 344 / 260 | 243 / 529 |
| Mixed 73 | 1,124 | 2,722 | 115 / 382 / 239 | 242 / 560 |
| Storm 29 | 0 | 951 | 0 / 512 / 320 | 127 / 832 |
| Storm 73 | 0 | 879 | 0 / 512 / 64 | 127 / 576 |
| Edge 29 | 788 | 4,096 | 354 / 2,242 / 386 | 481 / 2,434 |
| Edge 73 | 822 | 4,096 | 380 / 2,013 / 413 | 507 / 2,461 |

Zero-result storms favor early rejection. Mixed 29 saves 1,627 flag
reads versus Index but adds 286 writes, 144 bit extractions and 2,925
threshold comparisons. Those costs must be covered before it pays.
Edge forces full revelation and defeats that trade. Even on Mixed 29,
Cursor makes only 84 extra probes over Mask and avoids all 260 bit
extractions. The simpler cursor merits consideration.

## Accounting and replay checks

Sweep initializes N score slots and retains no IDs. Per batch it makes
one ticket per request, one cap lookup per positive quota, and one
initial link per group. It scanned 320 row positions in each run and
paid 85 and 86 sort comparisons on the mixed seeds. Index initializes
2M slots, fills its masks and combines adjacent buckets with M-1 ORs.
The progressive approaches initialize 2M+N slots. Each prefix method
does one cap lookup per viewer and keeps at most NM decoded IDs.
On both mixed seeds the retained counts were 116 and 115. A mask holds
N bits, so integer operations grow with N. Avoid allocating per-cap
structures for very large M or one-off sparse requests.

The script counts input flags, completed rows, candidate probes, threshold
comparisons, score or index writes, lowest-bit extractions and ID appends
separately. Setup slots, group discovery, sort comparisons, unlinks and
retained IDs are reported separately. Each method also constructs the
same 160 output tuples and copies the listed ID references. These counts
exclude data generation, independent verification and instrumentation.
They do not measure elapsed time.

All four methods matched direct full-sum filtering immediately and after
engine destruction. The replay also checks 576 tiny streams spanning all
two-row, three-flag inputs and ordered cap pairs, quota variations,
empty batches and reversals. The construction draws on familiar counting
indexes, bitmap filtering and short-circuit threshold evaluation.
