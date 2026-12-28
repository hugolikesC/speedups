# Rate changes that leave every displayed price intact

In a complete editable view, changing the underlying data can leave every
displayed value unchanged. A table of low-priced items illustrates the
cost. The packed order calculation groups subtotals by discount band and
multiplies an integer column for each band. That can replace many scalar
operations. It still creates a full tuple whenever the projection runs,
even when all rounded prices match the previous frame.

## Two quote streams

There are 192 active lines in 24 bands. Each band contains eight one-unit
orders priced from 144 to 200 cents in steps of eight. Starting discounts
are multiples of 1250 basis points from 1250 to 5000, so every starting
amount is an exact number of cents. Each of 49 batches changes every rate
by a common offset from its starting value.

* The first stream visits every integer offset from −24 through +25 once,
  including the initial zero. The 200-cent orders move by at most 0.48
  cents upward and exactly 0.50 cents downward. The downward tie rounds
  back up. All smaller orders move less. Every rate vector is distinct
  and every displayed frame has the same value.
* The second alternates between −25 and +26. For the 200-cent orders the
  first offset raises the amount by half a cent and the second lowers it
  by 0.52 cents. Both cross a rounding boundary. The other seven subtotals
  in each band move by at most 0.4992 cents. Exactly 24 rows change per
  transition.

In both streams the candidate first prices 192 lines at initialization
and 192 after the first batch. Two full batches reach the packing
threshold. The remaining 48 frames use 24 column multiplications apiece,
or 1152 total, plus column setup, weighting, summation and unpacking.
These counts follow from the code and input shape.

## An exact guard for a rate band

For a subtotal g, an integer discount d in basis points and the displayed
amount a, the required rounding rule is equivalent to

    10000(g − a) − 4999 ≤ g d ≤ 10000(g − a) + 5000

This follows by putting the rounded quotient between a inclusive and a + 1
exclusive. The one-unit asymmetry comes from converting the strict upper
bound on the numerator into a closed integer bound. For positive g, round
the lower endpoint up after division and the upper endpoint down. Reverse
the endpoints before division for negative g. A zero subtotal imposes no
restriction.

Intersect these integer ranges for every row in a band. A new rate inside
the intersection preserves every displayed amount, so the existing frame
and ranges remain valid. Store the new rate even when reusing the frame.
A later edit can expose a previously invisible rate. One test increases
a zero quantity after a hidden rate change to check this property.

The demonstration in `audit.py` collapses each batch to its final writes.
It falls back to rebuilding every price and interval if a line changes or
a rate leaves its interval. This is deliberately conservative. For n rows
and T batches of B rate writes inside the guards, setup plus processing
requires O(n + BT) expected work with fixed-width monetary inputs. Retained
output uses O(n + T) references because the inner tuple is immutable.
Making every frame separately requires O(nT) row references.

A production implementation could check only edited bands and retain
the original sparse or packed path for genuine changes. Recompute bounds
for any group whose members or prices changed. Use the extra divisions
selectively when many rate edits land inside the same rounding interval.
The same reasoning applies to shared calibration adjustments on a panel
of sensors displaying rounded integer readings. It requires an exact
preimage of the display rule and callers that can share immutable frames.

## What the checks cover

Run `audit.py` with Python 3.10 or later, passing the original module and
the improved module as the two arguments in that order. An independent
oracle applies every write in sequence. It rounds prices and pixel blends
by quotient and remainder and follows successive links for each sign.
The checks compare all tuple levels, plain integer leaves, order, empty
batches and retained replies across calls. The guard is also checked on
every order job.

* Four active lines exercise all 10001 integer discounts from zero through
  10000 after the packed path has warmed up. The largest subtotal is
  2³² − 1. Separate tables straddle the fractional field widths and the
  scalar cutoff. One extra robustness test covers signed adjustments
  and rates outside the usual discount range.
* Every ordered pair of three-stop link tables is visited. All four-stop
  permutations undergo swaps followed by a switch to a shared hub and
  recovery. Redundant writes force a second version off the swap path.
* Layer tests include both intensity directions, hidden writes revealed
  by later opacity edits, restoration within a batch and all 256 opacity
  values. Equivalent edit streams preserve the last value of each cell
  while changing write order and batch length.

The output counts distinct live frame objects by identity while the
complete replies are retained. Equality and exact types determine
correctness. Sharing an identical immutable tuple is optional.

Across 278 jobs the direct and improved methods agreed with the oracle on
13,637 complete frames containing 70,117 row answers. The guard agreed on
all 128 order jobs.

| Stream | Rows changed per batch | Direct frames stored | Improved frames stored | Guard frames stored | Guard row prices | Guard interval tests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Inside | 0 | 50 | 50 | 1 | 192 | 1176 |
| Crossing | 24 | 50 | 50 | 50 | 9600 | 49 |

On the first stream the improved method retained 9600 row references
inside the frames. The guard retained 192, with both returning 50 frame
references in order. On the second stream the guard stopped testing after
the first failed band in each batch and rebuilt every interval. This
can cost more than direct pricing. Counts exclude tuple headers, integer
storage, indexing and the arithmetic for guard construction. They give
no elapsed-time comparison.
