# Sparse calendar rules can make one packed table quadratic

A calendar with hundreds of candidate itineraries and just a few visitors
exposes a setup cost. Suppose every itinerary needs the same introductory
session and one private session. All visitors already have an appointment
at the introduction. The same failed check settles every answer.

The packed evaluator assigns each rule a counter lane. For each window it
stores a single integer with the multiplicity of that window in each lane.
This is useful when many schedules reuse the same windows. In the example,
every private window needs just one set bit, yet that bit's position grows
with its rule index. The cost arises even when there are no appointments.
The all-empty check comes after construction of the weights.

## Cost of a private bit

Let R be the number of rules, each with two checks. One byte suffices for
each counter including its guard. Private window j gets the integer
2 raised to the power 8j, with zero-based j. Its shortest unsigned byte
representation takes j + 1 bytes. The shared window needs R bytes. The
combined width of the weight values is R(R + 1)/2 + R bytes for just
2R rule entries. This is a representation count derived from the code.
It excludes dictionary overhead, packed endpoint changes, sweep levels
and the interpreter's integer layout.

Three schedules each contain time zero. The introductory window is
[0, 1) and every other window starts later. Separate diagnostic runs
count indexed fetches of window pairs with an instrumented tuple.
A fetch during compilation and a fetch during direct evaluation can
have different costs.

| Rules | Weight bytes | Output bytes | Direct fetches | Packed fetches | Lazy fetches |
|---:|---:|---:|---:|---:|---:|
| 32 | 560 | 96 | 96 | 33 | 3 |
| 128 | 8384 | 384 | 384 | 129 | 3 |
| 512 | 131840 | 1536 | 1536 | 513 | 3 |

On three empty schedules the same weights are built. Both the packed
and lazy methods then fetch zero windows. Counting only predicate
evaluations misses the entire difference in setup. No elapsed performance
conclusion follows from the counts.

## A way to avoid the allocation

Check for zero appointments before building any weights. For other jobs,
estimate the potential mask volume from the number of distinct checks,
the rule count and the lane width. If that volume greatly exceeds the
input incidences plus output size, try the row evaluator in `audit.py`.
It tests a window on first demand per schedule and caches the Boolean.
Finding the first appointment at or after the start suffices because
the appointments are sorted. A rule stops at the first failed window.
This takes one binary search per nonempty schedule on the shared failure
case and at most one per used window per schedule in general. Its extra
working storage is one row and the reached windows' Boolean results.

With many dense schedules that fallback may revisit every rule entry
per schedule. A selector needs to account for this cost. The same
choice occurs when routing events to subscribers. A condition with
only one subscriber can be expensive in a flat bitmap if the subscriber
has a high index.

## A second limit in byte search

Put n one-byte reports containing x ahead of one report of n copies of x.
Ask for n copies of x. Every short report starts a successful match in
the concatenated text, but all n such matches cross a report boundary.
The final match is valid. The joined input has 2n bytes and the n + 1
successful finds describe n(n + 1) matched bytes including overlap.
At n = 256 those counts are 512 and 65,792. The number of actual
character comparisons depends on the search implementation. A global
maximum-length check would still admit the phrase. Grouping reports by
length or testing only eligible reports would leave one possible match.

## Verification

Run `python3 -B audit.py` with the original and improved source files as
the two arguments. Their digests are pinned to the inspected versions.
The audit compares exact tuples of byte strings against direct evaluation
and a literal reference, then checks retained replies after later calls.
It also compares the lazy alternative on every calendar. All 379 batches
agreed across 2,057 rows and 95,283 rule bytes. The 782 retained results
remained intact.

Calendar tests cover all windows with endpoints from 0 through 3, ordered
rules of up to two such windows and sorted schedules of up to three
appointments from −1 through 3 including repeats. The audit applies an
increasing affine change of coordinates to force sparse lookup and
separately reverses the row order.
Other cases cover fractional times, touching windows, empty inputs,
counter transitions at depths 128 and 32,768 and both sides of the
schedule size cutoff. The audit also enumerates triples of short binary
reports, crosses the 256-report ownership threshold and tests byte,
ragged and large inventory counts.
