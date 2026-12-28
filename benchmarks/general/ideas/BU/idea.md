# Reuse adjacent ranges without materializing keys

An editor counts line feeds while scrolling. An audio display sums unsigned
samples in a moving window. An order report aggregates net cents over a growing
interval. In each case an exact range key can miss on every request even when
almost the entire result is reusable.

## Contract

`Windows(sources, scan, capacity, minimum, extra=0, protect=True)` takes an
existing fixed collection of immutable sources indexed by nonnegative integers.
Call `query(k, a, b)` sequentially with `0 <= k < len(sources)` and
`0 <= a <= b <= len(sources[k])`. The result equals `scan(sources[k], a, b)`.
Use a pure, deterministic exact integer scan of the half-open interval. Empty
intervals yield zero and sums over adjacent intervals must add exactly. The
caller observes results in request order. No future requests are needed.

For any source let P(x) be the sum before x. Given the old result for [l,r),
the new result is

    old + (P(b) - P(r)) - (P(a) - P(l)).

Compute each nonzero difference with one forward scan and the appropriate
sign. This handles growth, contraction and movement in either direction.
No prefix array is built. A hit with identical endpoints returns immediately.

## Admission and costs

Skip the cache below `minimum` items. Otherwise probe slot `k % capacity`
and compare the complete integer owner. An empty slot fills immediately.
On conflict remember just the challenger ID. A second touch replaces the
resident unless another challenger intervened. Resident hits preserve that
candidate. Setting `protect=False` replaces on every conflict.

For a resident, the edge scans cover D = |a-l| + |b-r| items. Use them only
if width minus D saves at least `minimum` items, plus `extra` when both ends
change. Otherwise scan the new range directly and refresh the anchor.
The thresholds are explicit caller choices in scan units. Any minimum of
at least one and nonnegative extra preserve correctness.

Setup allocates one list and K entries with two tag initializations each.
At most five fields per entry hold tags, endpoints and an integer result.
The collection remains live through one shared reference. Count that lifetime
if it would otherwise end sooner. Stable source indices must already exist.
There is no content hashing, slice key, sort or per-source index construction.
Changing the sources or the scan requires a fresh instance.

Each query pays dispatch, source lookup and a width test. Each probe adds
a remainder, slot access and tag test. A resident computes two differences.
A changed resident also tests the savings and makes either one direct call
or one or two edge calls with one signed update apiece. Apart from scan work,
these are constant operation counts, subject to integer bit lengths. Slot field
stores total `5 * admits + pending + 3 * (delta + refresh)` after setup.
Evictions are included in admissions. Exact hits write nothing.

## Reproduction and evidence

From this directory run `python3 -B experiment.py` and `python3 -B check.py`
with Python 3.10+. The first compares full ordered lists and counts submitted
scan lengths and calls. Meters and inspection of slot changes are confined to
the demonstration. The second checks all 784 ordered interval pairs on six
signed values, two mixed traces across four policies and specific collisions.

Each row has 64 queries, 64 direct calls, four slots, and a cold start.
Items are bytes, samples or order lines as appropriate. The counters describe
requested work, independent of native vectorization or physical memory traffic.

| Trace | Direct items | Cached items | Cached calls | Probes | Field stores | Evictions |
|---|---:|---:|---:|---:|---:|---:|
| Editor, 4096 wide, shift 7 | 262144 | 17224 | 124 | 64 | 200 | 0 |
| Editor, exact repeats | 262144 | 16384 | 4 | 64 | 20 | 0 |
| Audio, 512 wide, shift 2 | 32768 | 2288 | 124 | 64 | 200 | 0 |
| Orders, length 64 through 79 | 4576 | 316 | 64 | 64 | 200 | 0 |
| One hot owner and 32 colliding one-offs | 262144 | 135168 | 33 | 64 | 37 | 0 |
| Same, replace on first touch | 262144 | 262144 | 64 | 64 | 320 | 63 |
| Paired challengers | 262144 | 262144 | 64 | 64 | 192 | 31 |
| Alternating disjoint ranges | 65536 | 65536 | 64 | 64 | 194 | 0 |
| Width 16, minimum 1 | 1024 | 904 | 124 | 64 | 200 | 0 |
| Width 16, minimum 256 | 1024 | 1024 | 64 | 0 | 0 | 0 |

The editor direct loop can inline `bytes.count` with bounds. Two four-entry
exact LRU comparisons each do 64 lookups. Both scan 262144 bytes scrolling
and 16384 bytes on repeats. Offset keys use three integers. Content keys
add 64 partial byte slices totaling 262144 bytes submitted as keys in
**each** trace, even with 60 hits. This counts payload presented for hashing,
without estimating internal hash or equality operations. The audio example
prepares four shared memoryviews. Its two loops create 64 and 124 subviews
respectively and copy no sample payload. The order loops use indexed rows.

## Where a cheap scan wins

For four interleaved owners and 16 windows each, shift 7, two edge scans
visit 14 bytes. With minimum 1 and extra 0, width 15 is the first byte-count
saving. Width 16 saves just 120 bytes across the trace for 60 extra calls.
With illustrative thresholds 256 and 64, widths below 256 skip lookup,
256 through 333 incur maintenance without saving scans, and 334 first
qualifies for edge reuse. A known stream of tiny windows can use the direct
loop throughout.

For a linear cost model let F be fixed cost per scan, U positive marginal
cost per item and H total additional control and setup cost for the trace.
Include any lost inlining in H. Updating all 60 changed windows pays only if

    60 * (width - 14) * U > 60 * F + H.

At width 4096 the budget per update is 4082 item costs for the extra call
and amortized control. At width 16 it is two. Actual runtime crossover
depends on the native loop and host. No timings were taken.

## Limits and prior work

Direct mapping can thrash. Alternating distant windows on one owner discards
useful anchors. Precomputed prefix sums may suit heavily queried static data
when full indexing is affordable. Floating point reassociation, mutable
records, and cross-boundary matches violate the contract. Counting the
substring `aa` separately in two one-byte halves loses the match.

This combines familiar sliding sums, prefix differences, direct-mapped
caches and second-touch admission. The practical choice here is to store
one movable range per resident and charge the edge calls before reusing it.
No novelty or universal speed claim is intended.
