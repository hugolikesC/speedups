# When distinct preview settings produce the same decisions

The independent replay agreed with both implementations in 592 batches
containing 24,386 previews. The main limitation I found is that a cache
key can keep changing even when the entire computation has the same
outcome. This can multiply both computation and the storage retained by
the caller.

## A width sweep with one changed word

Use 256 words of length 63 and a final word of length 64, with zero
indent. Try every width from 64 through 126. The first word passes its
initial test at 64. Two of the shortest words need 127 units including
the separator. Every preview therefore ends a line after each word.

The advances are 64 and 65. Their greatest common divisor is one, and
the prefix span of 16,449 exceeds the dense table limit of 4,112. The
improved renderer takes the sparse path. Its 63 distinct keys each
require one initial predecessor search and another 256 searches for
continuations. That gives **16,191 searches and 16,191 tuple slots** for
one layout, in addition to prefix setup, the divisor calculation, cache
accesses and output references. Direct replay checks 16,191 words.

The demonstration records the range of widths that give exactly the
same break decisions. For a given indent and occupied length, the
admission threshold is the occupied length plus the new word length
plus one. Each admission gives a lower bound on width. Each rejection
gives an upper bound one below that threshold. Intersect these bounds
while scanning. If a new width lies inside, the first decision agrees
and leaves the same occupied length. Induction gives all the subsequent
decisions and the same immutable tuple. An empty paragraph imposes no
bounds.

In this sweep one scan of 257 words certifies the entire range. The
demonstration still processes all edits and stores all 63 output
references. It saves one interval per effective indent. With Q edits,
N words and K interval misses this costs O(Q + KN) under ordinary
constant cost integer and dictionary operations. Each miss also pays
for recording bounds.

A practical extension would combine the interval with the existing
exact cache. Test the last interval first, then fall back to the exact
key before building a new layout. On alternating widths 126 and 127
the single interval alone misses on every change. The exact cache
needs only two layouts. For long lines the predecessor search can
supply bounds from the last admitted and first rejected words because
positive advances increase monotonically. Preserve the separate first
word test and omit the lower bound for a word forced onto a new line.

## A second way to remove redundant keys

With 255 or more gray intervals the quantizer returns every in-range
integer unchanged. Rounding to an interval introduces at most 127
units of numerator error since 255 is odd. Rescaling divides that
error by at least 255, so rounding again recovers the original integer.
Out-of-range samples clip to the same endpoint for every interval
count. Thus even with offset and feedback, identical incoming error
gives both identical output and identical outgoing error. Cap the
interval count at 255 **before** looking up a render. Keep the original
integer in the settings returned to the caller.

The test uses 12 repetitions of the byte ramp, an offset of 16 and
feedback of seven eighths. It requests each count from 255 through
318. The nonzero offset bypasses the unchanged-strip shortcut. The
strip has 3,072 pixels, so the improved implementation constructs
64 transition tables with 49,152 entries in total and runs 196,608
pixel steps. These counts follow from the loop bounds. The scalar
demonstration evaluates 3,072 pixels once and does 64 cache lookups.
The cap gives no extra reuse for counts below 255.

The table counts distinct live preview objects observed in the returned
tuples. Identity sharing is optional. The correctness test compares
values and exact types independently of these counts.

| Input | Edits | Distinct values | Direct | Improved | Demonstration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coprime word advances | 63 | 1 | 63 | 63 | 1 |
| Alternating widths | 48 | 2 | 48 | 2 | 48 |
| Equivalent quantizers | 64 | 1 | 64 | 64 | 1 |

Neither the counts nor the operation bounds establish elapsed speed.
The same distinction matters when caching a machine allocation schedule
under changing release deadlines. A group of deadlines can share a
schedule if every admission test and subsequent state agrees. Charges
based directly on the precise deadline still need separate evaluation.

## Reproduction and limits

Run `python3 -B audit.py ORIGINAL_FILE IMPROVED_FILE` on the reviewed
sources. The scalar reference builds complete lines, selects the first
minimum in a list of worker availabilities, and uses integer quotient
and remainder rounding for gray values. Checks compare every nested
reply and final settings in order.

* The 129 layout batches include every string of up to four lengths
  drawn from 1, 2 and 3, plus dense and sparse predecessor boundaries.
* The 426 scheduling batches include all nondecreasing arrival sequences
  through four jobs over six arrival and duration pairs. Tests exercise
  zero finishes, tied starts, extra workers, inactive edits and 97
  distinct late starts for two jobs.
* The 37 gray batches include every byte at interval counts 1 through
  260, clipping, feedback boundaries, and strips of length 3,071,
  3,072 and 3,073.

Seventeen batches also split replay at the midpoint, resumed from the
returned settings and checked saved answers after subsequent calls.
The two demonstrations ran on all 166 layout and gray batches.
Coverage is finite and uses nonnegative durations, valid selectors,
positive word lengths and interval counts, and feedback numerators
0, 1, 4, 7 and 8 over a denominator of eight.
