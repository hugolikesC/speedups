# Reuse threshold sets when the next answer changes

Consider a list of shipping services in contract order. A parcel needs the
first service within its price and transit limits. Precompute the services
below each price threshold and each transit threshold. Intersect two sets
and take the first surviving position. A new pair of limits can give a
new answer without repeating all the service comparisons. This works
when prices and transit estimates stay fixed throughout the queries.

The same idea applies to admission and signal detection. Sort the positions
of a fixed array by value. Starting with zero, set one bit per position in
that order, saving each intermediate integer. Position zero is the least
significant bit. A right binary search for a limit gives the mask of all
positions at or below it, including every tie. Addition of the individual
bits works because each position occurs exactly once. When values already
increase in input order, a single prefix length represents the set.

This combines familiar bitmap indexing, prefix sums and binary search.
The strong control uses prefix searches and caches pulse answers by rank
pair. The optimized control records comparison ranges for whole replies.
The competitor separates line breaks from pagination, certifies recent
admissions and allows delayed rearming. The implementation here keeps
the first two of those specializations. It also uses the positions inside
the sets to solve new admission and detection queries directly.

## Finding all pulse starts

Let L mark samples at or below reset and H mark samples strictly above
the trigger. The detector starts armed. A start disarms it and only a
later sample can rearm it.

When L and H are disjoint, the start mask is `H & (L - H)`. An incoming
binary borrow means the detector is disarmed. A high sample creates or
keeps a borrow and has difference bit one exactly when there was no
incoming borrow. A low sample clears the borrow. A neutral sample passes
it through. Masking by H discards irrelevant bits, including any sign
extension. For example, levels 8, 9, 2, 7 with reset 2 and trigger 5
give L equal to 4 and H equal to 11. The result is 9, marking 0 and 3.

If the sets overlap, every sample belongs to at least one. A sample
in both toggles the state. A low-only sample forces armed and a high-only
sample forces disarmed. Let P mark odd positions. Define the phase before
each sample as the armed flag XOR position parity. A toggle preserves
phase. The following calculation handles the remaining changes.

```python
fixed = L ^ H
set_after = fixed & (H ^ P)
phase = fixed ^ (fixed - (2 * set_after + 1))
starts = H & (phase ^ P)
```

At a fixed position, the outgoing phase is the high bit XOR the current
parity because parity flips at the next sample. Subtract one at position
zero for the initial true phase, and immediately after each fixed position
that sets phase true. Each subtraction flips bits through the next fixed
position inclusive. The intervals cannot overlap since a new subtraction
can only start after a fixed position. XOR with the original fixed mask
therefore marks exactly the incoming true phases. This step depends on
the two specific state transitions of this detector.

For each request the indexed path performs two rank searches and a
constant number of operations on integers up to about n bits long. Each
such operation can touch every machine word. Decoding removes the lowest
set bit repeatedly in increasing order and can require quadratic bit work
for dense starts. Up to 256 decoded masks share immutable reply tuples.
The table clears when another entry would exceed that cap.

## Admitting jobs in order

Two cumulative arrays give the longest affordable initial prefix. Costs
are nonnegative, so the final totals of that prefix certify every earlier
acceptance. The suffix initially uses a scalar walk. Once completed walks
have visited at least n positions, a further nontrivial suffix can build
two threshold indexes. Intersect the CPU and memory masks for the
remaining budgets and discard positions already considered. All positions
before the first surviving bit in this suffix fail at least one test.
Accept that bit, charge its costs and repeat. This preserves priority by
induction. With k suffix admissions, at most k + 1 intersections are needed.

The last reply remains valid above or at its final totals and below
strict upper bounds on both budgets. Each scalar rejection supplies one
failed requirement. At an indexed step, take the next larger individual
cost on each axis, if present, and add what was already spent. Staying
below these bounds preserves every failure in the skipped span. A global
minimum that exceeds a remaining budget similarly certifies the whole
tail. Taking the tightest bounds preserves all rejections while the final
totals keep all selections feasible. These bounds can be conservative.

## Retaining alternate page layouts

Cumulative widths are ordered, so each line needs only one prefix search.
Always place the first word. For a longer line the included width gives
a lower bound. Adding the first excluded word gives a strict upper bound
when one exists. Intersecting these conditions gives exactly the widths
with those line ends, since each unchanged end fixes the next start.
This also covers zero widths and forced overwide words.

Keep up to 32 disjoint width intervals in sorted order and clear them
on overflow. Binary search finds an earlier layout after a preset change.
Each layout remembers the requested page groupings by line capacity,
clipped between one and the line count. Setup takes one prefix pass.
A new layout of m lines takes m binary searches and a new grouping copies
at most m line ends. Insertion can shift up to 32 entries. Many distinct
heights can retain many groupings, all of which also appear in the output.

## Work examples and limits

The following counts follow from the synthetic cases in `check.py`.
They count different operations separately and imply no elapsed time ratio.

* With 96 unit words and unit line height, alternate frames (8, 3) and
  (12, 5) for 32 pairs. Both prefix approaches build 97 cumulative values.
  The competitor searches for 640 line ends across 64 layouts. Retaining
  both intervals takes 20 line searches and two groupings plus interval
  lookups. The optimized control can also retain both replies.
* Use 128 jobs (i, 129 minus i) for i from 1 through 128. Budgets
  (j, 128 minus j) for j from 1 through 127 admit nothing. The direct
  scan visits 16,256 jobs. The competitor visits 256 suffix positions
  before building two cheaper-successor tables. It then visits j + 1
  positions per request since memory falls at every step, for 8,506
  suffix visits in total. Here one 128-position walk precedes two
  128-position indexes and 126 empty intersections. Both approaches
  still build two prefix arrays and search them twice per request.
  Each intersection also takes two rank searches.
* For samples 0 through 255 and requests (i // 2, i) for i from 0
  through 127 every reply is the singleton i + 1. The competitor and
  strong control each visit 32,768 samples because every reply changes.
  The indexed detector sorts 256 positions, builds 257 masks and uses
  256 rank searches, 128 disjoint subtractions and 128 decoded indices.

An index for n positions needs O(n log n) comparisons and up to n squared
bits of stored mask payload, plus object overhead and linear arrays.
Building the masks can do quadratic bit work. Indexing is disabled when
n squared exceeds 2 to the power 23 per index. Larger jobs use scalar
suffix walks. Larger signals sort distinct levels and scan on changes
to the previous rank pair. All preparation and reuse stay within one call.
Limits must be nonnegative integers smaller than 2 to the power 256.

For a single request (9, 9) on 1,024 identical samples of value 9,
a direct pass tests 1,024 samples. The indexed path builds 1,025 masks
with 524,800 significant bits in total and no opportunity for reuse.
It is likely to lose there. Dense admissions can also make repeated
intersections expensive, while a stable setting may let the competitor
answer most requests with only a range check. These methods rely on
fixed data and application-specific rules for composing ordered sets.
They give no general improvement guarantee for arbitrary decision code.

Run `python3 -B check.py trial.py competitor.py` with the two source
locations as arguments. The checks compare complete nested tuples,
ordering and types across five methods, including saved replies.
