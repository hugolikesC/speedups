# Answer sparse snapshots in request order

A snapshot at position t describes the state after t events. Queries can
go backwards, repeat positions or contain empty groups. The aim is to
avoid constructing a chronological index when recent events already
determine the answers.

The dense prefix method saves every state through the final requested
event. The sparse sweep and two-endpoint suffix test sort distinct query
positions first. The closest alternative combines that sort with inverse
thresholds, intersecting clamps and packed prefix sums. This implementation
uses those same transition identities. It defers indexing until a dependency
exceeds a fixed budget and separates the packed inventory walk from the
actual inventory level.

## When can the index disappear?

Keep only the last exact position and state, initially position zero.
For a later request, use that state as a checkpoint. For an earlier
request, use the initial state. Emit a repeated state immediately and
advance by one event directly. Otherwise examine at most 64 events back
from the new position.

* If their composition is constant on the state domain, emit its value.
* If the scan reaches the checkpoint, apply the composition to that state.
* Otherwise discard the tentative pass, sort the distinct positions and
  solve disjoint gaps. Reassemble both levels of the original order.

The first two rules preserve the checkpoint invariant by induction.
Nothing tentative escapes on failure. The budget limits the cost of
revisiting overlapping histories. It is a policy choice, independent of
the input size. For example, a request for position 700 followed by 90
needs no chronological sweep if the events at 90 and 700 each force the
state. A later request for 91 can then advance directly from 90.

This scheduling rule also works with the original two-endpoint test for
any bounded monotone update. For example, a paint editor replaying brush
opacity increments with saturation can resolve scattered thumbnail
requests from recent strokes. Equality at the endpoints suffices by
monotonicity. Nonmonotone updates need a different proof of independence.

## Exact transitions

For smoothing, nine bytes in chronological order give the map
`(x + S) >> 9`, where byte i contributes its value shifted left by i
bits, starting at zero. This follows by repeated integer halving. Since
x lies in 0 through 255, only one carry is possible. The carry requires
x to reach `512 - (S & 511)`. Pulling a threshold k back across pixel p
gives `2*k - p`. A threshold outside 1 through 255 decides the carry
without older pixels. The competing implementation starts with twelve
bytes. Nine can require extra backward tests.

For viewport height h, focus row r clamps the top into the interval from
r − h + 1 through r. Intersect with the legal domain from 0 through
256 − h. Overlapping clamps compose to their intersection. If an older
interval is entirely on one side, all its values clamp to the nearer
endpoint of the suffix. Touching at one point also decides the answer.

For capacity C, a suffix maps y to `clamp(y + delta, low, C + high)`.
Initially delta, low and high are zero. Prepending a sale subtracts the
sale from delta and can lower the upper bound to C + delta. Prepending
a delivery adds to delta and can raise the lower bound to delta. If a
new bound reaches or crosses the opposite bound, that opposite bound is
the fixed result. Otherwise these endpoint updates follow by evaluating
the monotone map at the extremes. The sorted pass can keep scanning
past 64 events until independence or the previous checkpoint.

## Inventory after a real clip

The rival's packed scan certifies an initial stretch without clipping.
For a long unresolved history, the new version instead starts a virtual
walk at 112. Blocks contain 256 to 16384 events. Deliveries and sales
must fit in 0 through 31. A common minimum m can first be subtracted
from both flows and capacity when the reduced flows fit and m < C.
This works even for a starting stock above the reduced capacity because
`min(x + a - m, C - m) - (b - m) = min(x + a, C) - b`.
Use the reduced quantities below.

Let B be 256. Pack deliveries A and sales S as little-endian integers.
Set D to 112 + A − S. Multiplying D by the n-digit repunit M in base B
forms the cumulative levels in the low n digits, subject to carry checks.
For D = 255q + r, the identity 255M = B^n − 1 gives
`D*M = q*B**n + r*M - q`. Thus repeating byte r and subtracting q
modulo B^n uses one division of an n-byte quantity. A negative result
needs one addition of B^n. Since the flows are at most 31, the quotient
magnitude is below M for these block lengths and r is at most 254.

Keep post-sale virtual levels p only through the last consecutive byte
in 0 through 224. Before the first invalid step, the next pre-sale
level f is at most 224 + 31 = 255. A negative post-sale level wraps to
at least 225. No earlier byte has carried or borrowed. This proves the
retained levels exactly, and adding the sales back produces f on that
prefix.

Actual stock is the virtual level plus an offset z, initially x − 112.
A delivery caps z at C − f and a sale floors it at −p. Across a gap,
all those clamps have a common interval if

    -min(p) <= C - max(f)

In that case clamp z once to this interval. Every point inside survives
every update. A point below the interval reaches its lower endpoint when
the strongest floor applies, and the upper case is symmetric. This
handles real clips. For instance, with capacity 12, initial stock 11 and
repeated additions and sales of 8, the virtual levels stay at 112 and
the upper offset is 12 − 120. The first real event gives 4 and every
later event preserves it.

A byte translation first checks for a prefix where p + z stays between
0 and C − 31, making extrema unnecessary. On incompatible bounds or
unsupported flows the solver can resume from the last certified state.
A virtual range failure permits rebasing when at least half the attempted
block was consumed. Shorter progress ends packing to bound repeated work.

## Costs and checks

For Q groups, R positions, D distinct positions and last position E, a
successful first pass costs O(Q + 64R) including output, with constant
working storage beyond output buffers. Fallback adds expected
O(Q + R + D log(D+1) + E) work, O(D) indexing storage and fixed-size
packed buffers. This counts block conversions, single-digit division,
byte checks and extrema scans. Each continued block consumes at least
half its attempted extent. Bounds assume unit-cost scalar arithmetic.
Very large capacity integers have additional bit costs.

Run `check.py` with the original and competing Python modules as its two
arguments. The independent dense oracle checks types, order and retained
replies. Separate diagnostics repeat the first pass and any packed scan
to report which work was needed.

Across seeds 1 and 2 the three ordinary jobs completed 421 requested
positions without sorting or building the 417 distinct-position entries
summed across jobs. Both balanced jobs required fallback. Packing covered
8751 and 7709 events respectively. The corresponding clip-free prefixes
from position zero were 7216 and 7709. These are coverage counts.

Repeated distant requests can redo the same 64-event scan many times.
One late unresolved query can also force the entire tentative pass to
be redone. In the 4096-event alternating 0 and 127 equal-flow check,
the range guard rejected packing and the state stayed dependent on the
input. A forward sweep may cost less there. No elapsed-time advantage
or universal improvement follows from these checks.
