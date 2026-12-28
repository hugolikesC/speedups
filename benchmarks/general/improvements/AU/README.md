# Sharing ordered output after different starting states

`improved(payload)` answers independent requests for a repeated schedule. Each
reply gives the final state, the updated integer total and the exact bytes in
emission order. Each call builds and discards its own index.

Consider 64 workers and 32 tickets. Any worker can take any ticket except
the second, which only worker 31 can take. Clients starting at workers 2
and 5 get different first assignments and wait different amounts. Both
clients assign the second ticket to worker 31. Everything after that choice
follows the same path for as long as both requests continue. A lookup keyed
by the starting cursor alone misses that opportunity.

The general step is to find a point **inside** a round where different
starts have the same future. Keep the prefix bytes, charge and position
needed to enter there. Index the remaining ordered output once. When starts
stay distinct, a proof about which output positions can differ can serve
the same purpose. This requires a deterministic schedule, a complete state,
additive charges that never affect decisions and immutable replies.

## What the index shares

The original shared cycle method records states at round boundaries. The
independent controls add circular line prefixes, modular pixel periods,
doubled eligibility masks and safe stock intervals. This implementation
uses those methods and changes the unit of reuse. The reductions below
depend on the application.

**Line wrapping.** Subtract the first completed line and keep its score and
one output byte. The next item on an empty line determines every following
completed line, even across schedule boundaries. Positive widths let a
binary search on circular prefix sums locate that item. Trace each new
item phase once. Stop at a cycle or link to a previously indexed path.
The control traces the entire reachable path separately for each first
phase. Here all phases on a trace share its byte positions and prefix sums.

If the remaining width is A and the line limit is W, stop at the first
cumulative completed width at least A − W. This leaves an exactly full
last line open. For a long request subtract whole cycle widths until the
target lies in the recorded cycle, adding the corresponding scores and
byte counts. Strictly increasing completed widths make the lower bound
unique. Subtract the prefix score at the entry position.

**Dispatch.** A worker chosen for a given ticket fixes the next cursor.
Charge the distance to that choice separately, including any wrap. For
schedule length m let F be the number eligible on the first ticket and H
the number eligible at position i, counting from zero. Starting a trace
there costs at most iF prefix steps and mH steps in the rotated schedule,
plus first choices for distinct cursors. Try a later position only when
that bound at least halves mF. The threshold is a heuristic for the extra
prefix handling. Batches with fewer total rounds than anchor choices use
direct mask selection.

Record each cursor and cumulative charge at the original round end,
before entering the next prefix. A path lookup subtracts the charge already
spent reaching its entry. Each extra lap adds a full cycle charge. The
final slice excludes the next prefix and its skips. In both path methods,
joins lead to older traces and therefore terminate. Repeated tapes grow
by whole loops, at least doubling when extended.

**Dithering.** Let L be the scale, S the round sum, g their greatest common
divisor and P = L/g. Every start has the form (kS mod L) + z with
0 ≤ z < g. Multiplication by S/g permutes the P row indices, so its modular
inverse locates k. A single row suffices when P = 1. Merge overlapping
requests on this circle and render just the covered rows at the smallest
offset needed. A full period permits direct slicing. A table for all
offsets is used only when its base strips fit in the longest output and
the number of offsets is at most the request count.

For an interior level prefix of sum T, the cumulative light count in row k
is ⌊((kS mod L) + z + T) / L⌋. Increasing z from zero
to g − 1 can raise this count just once, in at most one row. Writing
T = qg + r, the row solves k(S/g) = −1 − q modulo P and the threshold is
g − r. When r is zero the threshold is unreachable. The last prefix is
always divisible by g. Adjacent differences give the emitted bits, so a
changed prefix flips two adjacent parities. Applying all flips at a
threshold handles coincident changes, including zero and full levels.
Each final difference is zero or one, so parity recovers it exactly.
Division of the original start plus nS by L gives the total gain and
final residual, independent of this byte construction.

**Inventory.** Include zero among the running prefix sums. Write −a and b
for their extremes and C for capacity. While a + b ≤ C, actual stock is the
current prefix sum plus the starting stock clamped to the interval from a
through C − b. Each new extreme narrows that interval, proving the formula
by induction. Only one side can clip for a given start. Find the first
record exceeding the available room. Its excess depends on the start.
Every later event on that side is the difference between adjacent records,
so a single byte suffix supplies them all.

If the range first exceeds C, the crossing step forces every stock to the
same wall. Starts that already clipped on the opposite side emit an extra
event of size a + b − C there. The remainder runs once and all later
rounds start at the same stock. Otherwise reflect negative drift and let
d ≥ 0 be the resulting drift. After correcting a possible initial deficit,
drift proceeds freely up to the first upper clip. That round ends at
C − b + d, a fixed point. Division gives the first excess and number of
fixed rounds. With zero drift there is no repeated clipping in this case.
Reflection also exchanges the event tags and the side charged for losses.

## Work and limits

The following counts follow from the loops on four cases in `check.py`.
They isolate specific work and exclude byte copies. They give no runtime
ranking.

| Input | Unit | Independent control | This method |
| --- | --- | --- | --- |
| Width 47, 61 unit items, all 48 starts, 80 rounds each | Full line transitions traced | 48 × 61 = 2,928 | 61 |
| 64 workers, second ticket fixed as above, all starts, 3 rounds each | Lowest set bit selections | 64 × 32 = 2,048 | 64 first + 64 prefix + 31 trace = 159 |
| Scale 4,096, five levels, 32 overlapping windows | Pixel updates by simulation | 272 × 5 = 1,360 | 44 × 5 = 220 |
| Capacity 300, 100 pairs of +2 and −1, 40 starts, 5 rounds each | Stock changes scanned | 200 + 40 × 400 = 16,200 | 200 |

The line phases advance by 47 modulo 61, visiting every phase. Both
methods also build 61 prefix increments and locate 48 first wraps.
Dispatch builds 32 masks and scans possible anchor positions. The pixel
windows cover three circular runs of 21, 13 and 10 rows. Merging requires
sorting, then five prefix checks and three pairs of flips. The stock
example reaches 299 after one round from each start. Indexing processes
100 high records and makes 41 suffix searches. Both methods still return
35,280 event bytes.

For Q requests and B output bytes, charge O(Q + B) for replies and copies
in addition to setup. With ordinary dictionary costs and word arithmetic,
layout uses O((m + Q) log(m + 1)) work. Dispatch uses O(m + workers + iF
+ mH + Q) in the indexed case. Each path join consumes output, so the
number of joins is bounded by B. For U covered rows the pixel method uses
O(mU + (m + Q) log(Q + 2)) work plus the divisor and inverse computations.
Stock takes O(m + Q + E log(m + 1)) for E requests that clip. The path
indexes retain their visited states and labels, including any extra
transitions discovered beyond the requested endpoints. Tapes and working copies
can consume memory comparable to the replies. Very large integers add
arithmetic costs.

A single request can pay for a long trace. On 64 distinct one-row starts
at scale 4,093 with levels 2 and 1, both pixel methods simulate 128 pixels
and the interval index adds sorting. Stock forecasts that stay within
capacity need only the control's two extrema. Width and worker limits
also bound possible savings. Dense output can dominate all four methods.

Another use is replaying a periodic stream of compressed records with
dictionary resets. Preserve each client's decoded prefix, then reuse the
suffix from the same reset position if the decoder state there is fully
specified. A surviving dictionary entry or a counter used by a later
branch invalidates that equivalence.

## Checking

Run `check.py` with Python 3.10 or later and two arguments, the reviewed
`trial.py` followed by `competitor.py`. It compares the direct loop,
eight-round block cache, shared cycle method, independent controls and
this implementation on seeds 1 and 2, boundary cases and exhaustive
small families. It checks all tuple members, exact types, byte order and
saved replies after subsequent jobs.
