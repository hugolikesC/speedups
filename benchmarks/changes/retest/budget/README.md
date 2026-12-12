# How much reuse does a small TrackedMap miss?

**At 16 entries, the retest streams offered 9,144 avoidable calls. TrackedMap
saved 553 of them.** It made 44,267 calls for 44,820 requests. An offline
policy with exactly the same entry and admission rules needed 35,676.
The shortfall was 8,591 calls. Giving that offline policy the extra freedom
to skip admission would save only another 300 calls.

[Full results](RESULTS.md) cover every application in the initial and retest
suites at both of their published seeds. The initial suite showed a similar
pattern at 16 entries, capturing 17.0% of possible savings against 6.0% for
the retest suite. At 256 entries, all 48 stream and seed combinations matched
the unlimited eager-invalidation count. This is a descriptive follow-up
after both sets of synthetic workloads became public.

## The same policy can behave very differently

* The [tray dashboard](../../J/README.md) requests 18 trays in the same order
  each time. A least recently used cache just short of that size often
  evicts a tray before the next pass can use it. At seed 399989, moving from
  16 to 17 to 18 entries cuts TrackedMap calls from **844 to 539 to 119**
  across 864 positions. The corresponding offline counts are 193, 156 and
  119. In contrast, all 16 [garden walks](../../O/README.md) fit at 16
  entries, where both methods need 96 calls for 912 positions.
* The retest [meter chart](../K/README.md) requests 24 points at a time
  and shifts the set over the session. At seed 451719, 16 entries give
  TrackedMap zero hits on 672 requests. An offline cache saves 408 calls.
  At 24 entries both need 156 calls despite 48 distinct IDs over the full
  session. All 14 walks in the [guide index](../M/README.md) fit easily at
  16 entries, where both methods need 58 calls for 266 positions.

The four examples and the intermediate capacities 17, 18 and 24 were
chosen to illustrate effects visible in the data. A useful diagnostic for
repeated panels is to check capacity near the number of recurring IDs
and measure the result on the application's real request order.

## What is being compared?

[TrackedMap](../../../../speedups/tracked.py) admits every successful
miss when the result fits, evicts the least recently used result first
and invalidates a result immediately on an effective edit to a field it
read. Each distinct ID can hold one result. We set `max_entries=K` and
`max_edges=K*W`, where W is the largest number of distinct fields read by
any single call on the stream. Every set of K results fits the edge limit.
This isolates entry capacity. Actual memory usage also depends on the
size of keys, values, read sets and results.

The [offline bound](../H/PROOF.md) uses `policy="latest"`, `eager=True`
for tracing and replay, and `bypass=False` for compulsory admission.
Revision numbers capture effective edits even when a field changes and
changes back between requests. The schedule keeps the most useful valid
links between consecutive uses of an ID. One slot is needed to serve the
current request. An additional column uses `bypass=True`, so an incoming
miss can leave all K older results resident.

Both methods keep the original order including duplicates. Every stream
starts cold and capacity applies within frames too. The reported share of
possible savings is `(positions - tracked) / (positions - bound)`, using
totals within each suite. Longer streams carry more weight. With one slot
the compulsory policy has no eviction choice, so a perfect match can mean
very few calls saved.

The offline schedule uses future information. Its separate full trace
and planning passes are excluded from the minimum. Evaluator calls have
unit cost here, although some branches are much cheaper than others.
These numbers give no elapsed-time estimate or universal capacity target.

## Reproduce

Run from this folder with Python 3.10+ and only the standard library.

```sh
PYTHONHASHSEED=280173 python3 -B budget.py --check
PYTHONHASHSEED=280173 python3 -B budget.py --csv > observations.csv
```

Without arguments the script prints the Markdown report. It checks
workload hashes against both input manifests, compares every TrackedMap
output and exact type with direct execution and counts calls independently
of cache statistics. At 16 entries it also replays both optimal schedules,
checking their outputs and counts. The [offline checker](../H/check.py)
tests the solver against small exhaustive searches. `--check` recomputes
all 576 observations and compares the generated report byte for byte.
It passed on CPython 3.10.22, 3.13.18 and 3.15.3.
