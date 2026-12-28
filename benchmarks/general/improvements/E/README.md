# Share the expensive parts of signed range changes

A narrow edit can involve two enormous totals. Consider replacing a block of
128 paragraphs starting at 9 with one starting at 73. The middle 64 paragraphs
cancel. The old left strip has weight −1 and the new right strip has weight +1.
Successive edits one paragraph apart need nearly the same two strips. We can
share those measurements without indexing an entire library or sorting a
single list of all requests' events.

`improved(payload)` accepts the original signal, book and trail batches. It
returns a tuple of exact integers in request order. All preparation, including
the decision to build any index, happens inside the call.

## Local cancellation

The starting points are the signed interval sweep, compressed prefix sums
and the rival's endpoint matching and telescoping window differences.

* For an old range exchange its start and stop. Sort starts and stops
  separately within a small layout and pair equal ranks. This preserves the
  sum of prefix differences. At any cut the starts to its left and the stops
  to its left are both initial segments of the ranks. Only the excess ranks
  cross the cut, all in one direction. Above 64 pairs, combine signed changes
  at each coordinate first and sweep only the surviving boundaries. This
  yields weighted spans even for thousands of copies of one chapter.
* Orient trail edges by index before matching. Keep travel direction when
  finding connectors. A connector between neighboring indices is exactly the
  corresponding ordinary edge and participates in cancellation. Charge
  longer jumps separately using integer square roots.
* Signal starts and stops are already sorted progressions. Merge them,
  combining simultaneous changes. Between changes the current coefficient
  is constant. With zero total weight and a common intersection, the two
  outside strips have opposite coefficients given by cumulative taps.
  Process both together. Zero stride collapses to one weighted window.

Evaluate short residuals locally up to 32 samples, six edges or six
paragraphs. Combine small text pieces by sign because escaping is additive
and each paragraph costs eight extra bytes. A paragraph longer than 2,048
characters is deferred even in a short strip. These cutoffs bound repeated
local work. They are engineering choices.

## Sharing without a global comparison sort

All deferred spans enter one table. For each distinct boundary remember
the farthest stop starting there, or the boundary itself. While visiting
boundaries in increasing order, the farthest stop reached so far tells us
whether the gap to the next boundary is covered. No endpoint lies inside
the gap. A covered gap is measured once and added to a running prefix.
Reset the prefix across a hole. No deferred range crosses a reset, so
subtracting its endpoint prefixes gives the exact measure. Its weight and
answer index stay separate from all other answers.

Large tables use tiles of 256 integer coordinates. Include both endpoint
tiles of a span. Record only the farthest tile needed by each starting tile.
Pick an arbitrary pending start and walk right, consuming pending starts
encountered and extending the walk to cover their demands. Save the finished
run by its first tile. A later walk that reaches it can remove that record
and jump straight past the run.

The invariant is that finished runs are disjoint and contain no pending
start. A walk begins outside them and therefore enters each from its first
tile. A jump inherits the entire run, including any extension beyond the
current target. Each tile is discovered once and each jump consumes one
previous run. Consequently every span has both endpoints in one finished
run. Runs may be processed in any order. Sort cuts only within individual
tiles, retaining the exact gap test even inside a tile.

For D distinct cuts, sort directly when D is at most 128 or D times its
bit length fits within the deferred span count plus the longest span.
Otherwise bucket construction and traversal take expected O(D + U) work,
where U counts positions with a nonzero coefficient in at least one answer.
Every visited tile contains an endpoint or covered positions. No table
entry is needed for each interior tile.

## Dense signal exception

If the tap sum is nonzero, every sample in the common window intersection
matters. A preliminary pass counts only intersection portions beyond all
earlier right ends, giving a lower bound on distinct coverage in any order.
Build a dense prefix over the clipped request envelope only if all nonempty
filters qualify, this bound covers at least half the envelope, the sum of
intersection lengths exceeds the envelope and the table spans at most 32
samples per tap. This can measure holes but visits at most twice U samples.

## Cost and transfer

With R requests and input terms combined, expected work is O(R + U) for
signals and bounded layouts under usual dictionary and unit integer costs.
Large layouts add the sum of O(d log d) for their individual counts d of
surviving signed boundaries. Books also pay for characters in live
paragraphs. Index and answer storage is O(R), plus temporary slices and
joined text. Very large integers, allocation and repeated short pieces can
dominate. The method needs random access and pure additive terms. Rounding
intermediate results or requiring the old and new totals separately can
invalidate cancellation. A further use is comparing alternative billing
periods on a meter history with charges expressed in integer units.

Consider m changes in arbitrary order on m² positions. For each start i
from 0 through m−1 replace a block of length 2m by one shifted right m.
The two strip unions contain 4m−2 positions. For m above 32 the deferred
method uses expected O(m) work with bounded term costs. The rival exhausts
its budget and builds a prefix on m² positions. The signed sweep measures
the same 4m−2 positions as this method but sorts 4m events. The first
starts alone admit m! orders, giving a worst case of order m log m for
comparison sorting. This family applies to all three applications.

## Checks and limits

Run `python3 -B check.py` with the original and rival module files as its
two arguments. The check pins both inspected sources. It compares all five
methods with literal construction, checks exact types and order, retains
old replies, checks input preservation and tests 120 tile insertion orders.
There were 34 batches and 2,477 answers per method.

Counts use sample multiplications, paragraph entries fetched or distance
calculations including connectors. Pairs give seeds 1 and 2. These units
exclude planning, bytes per paragraph, arithmetic width and allocation.

| Batch | Signed sweep | Local rival | This method |
|---|---:|---:|---:|
| Transient | 436 / 513 | 450 / 530 | 450 / 530 |
| Book | 117 / 118 | 164 / 160 | 164 / 160 |
| Trail | 76 / 73 | 82 / 80 | 82 / 80 |
| Smoothing | 3884 / 3872 | 4096 / 4096 | 3884 / 3872 |
| Shifted signal, m = 64 | 254 | 4096 | 254 |
| Shifted book, m = 64 | 254 | 8192 | 254 |
| Shifted trail, m = 64 | 254 | 8192 | 254 |
| Repeated laps | 315 | 280 | 2 |
| Repeated one-sample strips | 2 | 80 | 80 |
| Dense envelope with a hole | 33 | 64 | 64 |

Repeated laps combine adjacent connector cancellation with multiplicity
compression. Repeated one-sample strips expose the cost of staying local.
On sparse short edits the rival can also avoid some of the dispatch and
length checks here. The evidence supports a conditional improvement for
shared costly residuals. It establishes no general elapsed speed advantage.
