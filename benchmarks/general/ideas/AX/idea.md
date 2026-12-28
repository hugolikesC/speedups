# One index budget for everyone reading a snapshot

Give all clients of an immutable input the same plan object. A client can
ask once and leave. The object pools **avoidable reads** across clients.
A large first batch can justify the build immediately. Repeated cheap
queries can leave the budget untouched indefinitely.

## Online rule

Let B be the full construction cost. Start with `left = B`. For a request
with direct cost D and indexed cost I, charge only `max(0, D - I)`.
If the charge is positive and reaches `left`, build **before** serving the
request. Otherwise subtract it and use the direct path. After purchase
use the cheaper path on each request. No future requests are inspected.

When a first-match scan has unknown length, apply the rule per token.
An indexed lookup costs one read. Probe at most `min(left, n)` records.
A hit or complete miss in s probes costs s − 1 extra. A first-row hit
needs no accounting. If the scan is unfinished at the cap, even the next
possible hit would cost at least `left` extra. Build now and look up the
current token. The abandoned probes count in full. This avoids charging a
long table scan for an early hit or overshooting by an entire batch.

## Contract and prices

Calls are sequential. Share the object explicitly, with no content hashing,
client registry or result cache. Use a new object on any input change.
Keep the snapshot and index private to the plan. Tuples, integers and
strings are immutable. Duplicates and request order survive. A unit is
one successful source record or table entry read, index slot write
(including initialization), or index lookup.

| Plan and result | D | I | B | Extra index slots |
| --- | ---: | ---: | ---: | ---: |
| Layout, summed height of w consecutive rows among n | w | 2 | 2n + 1 | n + 1 |
| Tones, p pixels through L byte transfer tables | Lp | p | 256(L + 1) | 256 |
| Labels, first translation per token among n rows | s | 1 | 2n + 64 | 64 |

* Layout takes nonnegative integer heights and valid half-open intervals.
  A running sum reads n heights and writes n + 1 prefixes. Subtraction is
  exact. Widths 0–2 still take the direct path after construction.
* Tones takes L ≥ 1 ordered 256-entry byte tables and tuples of bytes as
  integers. Applying every layer in order to each possible byte gives
  exactly the same transformation for any pixel run.
* Labels takes n ≥ 1 ordered (code, text) records and tuples of codes in
  0–63. A reverse pass fills a 64-slot table initialized to None. The
  earliest matching row wins and absent codes return None.

## Bound and break-even

Sum the cheaper service costs as M = Σ min(D,I) and the excesses as
R = Σ max(0,D−I), using the full hypothetical scan lengths for labels.
The best choice with hindsight costs M + min(R,B). It can stay direct or
buy at the beginning, since buying later saves no construction work.

If R < B the online plan pays M + R. Otherwise it pays M + B + P, where
P is excess paid before purchase. Known lengths give P < B. An interrupted
scan contributes exactly the residual budget, giving P = B. Thus every
prefix costs at most M + 2 min(R,B). After purchase the online plan beats
direct in these units exactly when R > B + P. This bound compares these
two service methods with a single permanent index and fixed prices.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The demo counts accesses through instrumented sequences. It checks every
complete reply against direct evaluation, a prepaid plan and independent
budgets per client, plus the bound after every call. Each main case uses
24 clients with five interleaved calls of varying sizes per client.

| Case | Output items | Direct | Prepaid | Separate budgets | Shared | Shared scan + build reads + writes + lookups |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Rows | 120 | 2496 | 473 | 2496 | 725 | 384 + 128 + 129 + 84 |
| Tones | 4056 | 16224 | 5336 | 16224 | 6560 | 1632 + 1024 + 256 + 3648 |
| Words | 240 | 2920 | 352 | 4193 | 464 | 121 + 24 + 88 + 231 |

Sharing matters even for a 24-record translation list. Separate clients
can each build near their last request. One 1024-pixel first call through
four layers also buys immediately, costing 2304 accesses versus 4096 direct.

**Overhead.** Each plan holds a source reference, an index reference and
one counter. Price discovery uses input length. Each interval or pixel run
uses one constant-time price test. Each token checks index presence. Only
unindexed tokens missing the first row additionally compute a cap and test
the budget. The demo reports these price tests and positive counter debits
separately (120/30, 120/54 and 9/8 above). A purchase publishes one index
and clears the counter. Dropping the plan releases the index, with up to
one reference release per retained slot. No client history is stored.

**Limits.** The counts exclude control logic, arithmetic, layer references,
allocation and release costs, and common input and output traffic. Each
pixel or token consumes one request value and emits one result. Each
interval consumes two endpoints and emits one result. Wall time may
favor direct evaluation, especially for tiny or frequently replaced inputs.
The demo's 384 first-row hits and 72 tiny intervals avoid construction but
save no reads. Stopping at widths 128, 128, 6, 3 on 128 rows costs 521
versus 265 direct. Five absent tokens cost 229 versus 120 direct. Repeated
snapshot replacement can repeat those losses. Concurrent construction,
eviction and partial indexes are outside the bound.

This combines familiar ski-rental reasoning, on-demand indexing and shared
materialization with prefix sums, table composition and dense lookup.
The contribution here is the explicit shared accounting and bounded
unfinished search illustrated across these workloads. No novelty claim.
