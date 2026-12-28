# Move-to-front reuse of integer decisions with sparse exceptions

Call `fn = policy.make(solve)` once for a fixed dataset. Call `fn(x)` on each
setting in arrival order and release it when the stream ends. The first call
evaluates the solver. Subsequent calls can reuse its complete reply even for
unseen settings.

For example, a page layout can choose the number of columns by comparing a
viewport width with a few thresholds and then compute positions for every
card. If three columns require 444 pixels and four require 596, the same
placements can serve widths 444 through 595, subject to the other decisions
on that path. A special layout at exactly 512 can leave one hole in that
range. A single cached answer still covers both sides.

## Contract and inference

The setting is an integer in the inclusive range 0 through 2^63 − 1. Its
only permitted use is a rich comparison with an exact built-in integer, in
either order. Comparisons may use any of the six operators. Later constants
may depend on earlier results. The solver must be deterministic and free of
side effects. It cannot inspect, store, convert or return the setting, or
use it in arithmetic, identity tests or truth tests. Replies must be stable
and immutable. The cache never compares, hashes or tests the truth of a
reply. Changing data requires a fresh engine.

On an inference miss a probe stands in for the setting. It starts with the
whole domain and tracks a half-open interval. A true `x < k` lowers the
exclusive upper bound to at most k. A false result raises the lower bound
to at least k. The corresponding cut for `x > k` is k + 1. Complements
give the other two order tests. Python dispatches reflected comparisons
to the matching probe method. Only tighter bounds are kept, so even huge
comparison constants leave small metadata.

Equality pins the range to one value when it holds. A disequality removes
the tested value when it lies inside the interval. The probe remembers up
to four distinct exclusions. For another such value it keeps the side
containing this query. Later cuts can leave harmless exclusions outside
the interval. This bounded representation can lose reuse.

Every step keeps the observed setting and preserves the tested Boolean
everywhere still admitted. Induction gives identical earlier decisions,
hence the same next test and bound, and ultimately the same complete reply.
The proof needs no assumption about monotonicity or equality of outputs.

## One lookup and one recency list

An ordered dictionary holds at most 128 records, most recent first.
A reference to the front record handles consecutive hits without a
dictionary lookup. Ranges use their lower bounds as keys. Individual points
use negative keys formed by complementing the setting. These include hits
on equality exceptions that previously lacked their own answer. Such calls
use the real integer and cache only that exact point.

A sorted list contains just the lower bounds of ranges wider than one
integer. Their outer intervals are disjoint, even before subtracting holes.
To see why, follow two probe runs up to their first differing decision or
choice of side at a full exclusion list. Different order outcomes or sides
force disjoint intervals. Different equality outcomes force one run to a
single point. If neither differs, all cuts and exclusions coincide, so the
existing entry would have answered the query. Exact point entries can
overlap a range and stay outside the sorted list.

After a front miss, the engine checks for a cached point if any exist. A
front hole then needs only an exact evaluation. Otherwise the front rank
rules out one side of the sorted list, including the front itself. Binary
search leaves at most one predecessor to check. On a miss, the same search
also locates the insertion position for a newly inferred range. Promotion
moves a dictionary entry to the front without moving sorted keys. At
capacity the least recent entry leaves first. Removing a range requires
one search for its key and an adjustment of the insertion position.

With C records, a front hit takes at most four exclusion checks after the
bounds test. Other hits use expected constant dictionary work and at most
O(log C) search work. Insertion and eviction can shift O(C) references.
Inference adds bounded work per comparison apart from integer comparison
costs. Construction starts empty. Storage is O(C) metadata plus the solver
and up to C replies, whose sizes are unrestricted. Releasing the engine
drops those references. Saved replies remain usable by the caller.

If at least 32 entries are present and all are points, the next miss probes,
then up to 15 misses use exact integer calls before probing again. Hits do
not consume this allowance. Discovering a range restores normal probing.
This limits inference work on streams of singleton decisions but can miss
the start of a reusable region. A stale wide range can also keep probing
active. The constants are policy choices.

## Checks and limits

Run `python3 -B check.py` with Python 3.10 or later. The checks compare every
answer with a direct call and cover both operand orders, dynamic thresholds,
extreme values, exclusion overflow, saved opaque replies, cache structure,
promotion, eviction, point sampling and interleaved engines.

| Deterministic stream | Distinct settings | Solver calls through policy | Direct calls |
| --- | ---: | ---: | ---: |
| Card layouts | 2048 | 10 | 2048 |
| Dense thresholds | 1024 | 1024 | 1024 |
| Exact repeats | 64 | 64 | 320 |
| Four passes over 128 bands | 512 | 128 | 512 |
| Four passes over 129 bands | 516 | 516 | 516 |
| Mixed settings | 777 | 494 | 869 |

These are observed solver invocation counts, including cold misses. They
do not measure runtime. In the 129-band cycle each eviction discards the
next needed answer. Dense thresholds likewise save no calls. Both streams
still pay for lookup and maintenance. The best opportunity is a costly
solver with repeated visits to a small set of broad decision ranges. For
cheap procedures even a reduction in calls may fail to cover the overhead.
