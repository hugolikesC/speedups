# When can a clipped history be skipped?

**This is a useful niche result.** The backward proof can eliminate almost
all work when a recent part of the history forces a limit for every allowed
delta. Its one restart is fragile. With three uncertain final events the
reviewed method visits more rows than direct replay. A change to the proof
recovers that case. A competing exact method also wins on some inputs where
the bounds reveal nothing.

## Transfer to sensor debouncing

Each sensor has an independent three-bit confidence counter. A frame covers
a contiguous group. Each counter adds weak or strong evidence, then clips to
[0, 7]. A recorded bit selects the low or high increment. Missing observations
leave that sensor unchanged. Only final confidences are requested. The
model assumes trusted per-frame bounds, pure callbacks, stable random access
and no dependence of the increment on prior state. Feedback, mandatory
notifications at threshold crossings and shared state would invalidate it.

Each dense test has 512 frames and 10 out-of-order requests for 8 distinct
sensors, including duplicates. The ordinary history alternates opposite
votes between adjacent sensors. Clear ends with seven frames in [1, 2].
Noise appends three mixed votes in [−1, 1] after the positive run, trimming
the oldest three frames. Striped ends with seven copies of one mixed
pattern. Every even sensor gets seven positive votes and every odd sensor
gets seven negative votes. Both signs really occur in every such frame.

## Two alternatives

**Fold** composes the exact suffix backwards. Represent it by
`F(x) = clip(x + shift, L, H)`, starting with `(0, 0, cap)`.
Prepending a step d changes the shift to `shift + d` and the endpoints to
`F(clip(d,0,cap))` and `F(clip(cap+d,0,cap))`. A clipped translation
maps an interval to the interval between its endpoint images, so this
representation is closed under composition. Stop at equal endpoints. Bounds
can settle the endpoint before decoding when even the smallest or largest
possible argument already lies on a flat part. Unresolved keys need their
seed once at the beginning. No replay or reverse budget is required.

**Peak** replaces one restart with a search for a guaranteed checkpoint at
any endpoint inside the budget. For a key, scan backward keeping the maximum
prefix sum of the remaining lower bounds, including the empty prefix.
Prepending a matching row computes `gain = max(0, low + gain)`. Keep the
previous maximizing endpoint on ties and reset it to the current row on
a strictly negative sum. Track the same quantity for `-high`.

If gain reaches capacity, the counter must equal capacity at the stored
endpoint. Every suffix up to that endpoint has nonnegative lower-bound
sum, since a negative suffix would give a greater earlier prefix. Without
upper clipping the total gain suffices. After any last upper clipping, the
remaining suffix cannot lower the final state below capacity. Apply the
same argument to `cap - x` to prove zero. Replay from that endpoint, or
from the seed if the budget expires. The endpoint matters. With cap 7,
steps +9 then −2 end at 5 even though their sum is 7.

## Comparable work

Entries are **row visits / delta calls**, including proof and replay.
Pull and Tail are the reviewed backward and fixed forward methods, both
with budget 64. The complete forward interval control is also checked.

| Family | Direct | Pull | Tail | Fold | Peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| Clear | 512 / 4055 | 7 / 0 | 64 / 0 | 5 / 32 | 7 / 0 |
| Noise | 512 / 4055 | 514 / 4055 | 67 / 24 | 8 / 52 | 13 / 24 |
| Striped | 512 / 4096 | 514 / 4096 | 576 / 4096 | 7 / 56 | 576 / 4096 |
| Alternating | 512 / 4096 | 514 / 4096 | 576 / 4096 | 512 / 4096 | 576 / 4096 |
| Pinned | 512 / 0 | 576 / 0 | 576 / 0 | 512 / 4096 | 576 / 0 |

In Noise, Pull makes 5,654 range comparisons, visits 4,112 matched pairs
and loads eight seeds. Peak uses 143 comparisons, 104 pairs and no seeds.
Tail uses 737 comparisons, 536 pairs and no seeds. Fold uses 88 comparisons
and 64 pairs including four skipped, with no seeds. Peak spends five more
rows than Fold to save 28 calls. Here a call is only a bit extraction.
The preferred method depends on call cost and state maintenance.

With t mixed final votes, Peak uses 7 + 2t rows for t up to 57. A forward
tail tuned with hindsight to 7 + t rows matches it. With 58 mixed votes
the fixed budget misses the proof by one frame, causing 576 visits. Pinned
starts at capacity with [0, 1] increments that are zero on every requested
sensor and one on another covered sensor. Direct exploits the seed and
never decodes. Fold decodes all 4,096 pairs. Prefer direct replay when
the seed and one-sided bounds already pin the answer. Peak is useful when
calls are costly and recent signed runs are plausible. Fold needs a reason
to expect early saturation from the actual votes.

## Setup, storage and replay

All paths deduplicate the q requests, sort u distinct keys, then perform q
result lookups. Each row uses a binary search and descending comparisons.
Every matched pair includes a state check. A live pair updates one state
or settles a key. Fold starts with u triples. Peak starts with u quadruples
and creates one cut and value per key plus a filtered replay list. The
reviewed pull copies u active keys, stores requirements and may shift
entries upon deletion. No method keeps state between calls. With 64
singleton frames settling keys in ascending order, Pull makes 392 range
comparisons and shifts 2,016 entries. Stable ranks in Fold and Peak cost
512 comparisons and zero shifts but can revisit settled keys. All use O(u)
working storage besides the input and output. Counts omit interpreter,
allocation and physical memory costs.

Run `python3 -B independent.py` for the standalone demonstration or supply
the reviewed `experiment.py` path as the only argument for all six methods.
Checks use a fresh chronological replay per request, verify callback counts
and compare saved replies again after later calls. The cross-check covers
4,666 small cases, six families and seven tail lengths. The alternatives
use familiar clipped translation composition and maximum subarray reasoning.
