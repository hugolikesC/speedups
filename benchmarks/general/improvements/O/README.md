# Reuse packed byte columns across changing expressions

An image editor can try a series of opacity masks on two fixed layers.
Each preview can change thousands of pixels. The background and the
bitwise difference between the layers only need packing once. Even an
entirely different opacity column can select the same pixels when the
values stay on the same side of the threshold.

`improved(payload)` applies this idea to four independent byte pipelines.
The input is a tuple of operation, settings and equal-length byte columns
per block. Each reply is a plain byte string of the original length.
The result tuple preserves block order, duplicates and empty blocks.

## Two opportunities for reuse

Keep one recent calculation per operation inside a call. Separate a
group of columns from the remaining input. If the group is equal to
the stored one under the same rules, its intermediate value is valid.
Independently, map the last input to the exact bytes its consumer sees.
When these bytes, the other columns and settings match a saved result,
return that immutable result directly. A fully repeated block can
bypass even the translation. Equality checks use the actual values.

| Operation | Reusable calculation | Last input |
|---|---|---|
| Stencil | Packed background and its XOR with the foreground | Opacity mapped to zero or 255 |
| Rate | Packed sum of weight and distance charges under the current tariff | Fee for each service ID |
| Meeting | Majority of three host masks for full hours | Room mask for full hours |
| Switches | Previous packed banks, including a bank that becomes the next left input | Current bank |

The switch case uses XOR directly and shares all-zero replies by length.
It has no many-to-one final lookup. A uniform stencil returns one layer.
A single exceptional run needs only slices. When several runs are confined
to at most half of a block of at least 512 bytes, the first and last
exceptions bound the part that needs packing on a cache miss. Elsewhere
the first pixel's choice applies. That size rule is a heuristic.

A further use is checking a batch of candidate shipping dates against
fixed warehouse and carrier calendars. Compute the intersection of
the fixed masks once. A new destination only needs its delivery mask
and one intersection with that result.

## Why the transformations preserve the answer

For a function of the form H(P(columns), Q(last)), equality of both
arguments to H implies equality of its output. No inverse of Q is needed.
For example, service IDs can differ everywhere while yielding identical
fees. Immutable inputs keep comparisons valid, and each tariff change
that installs new tables discards the earlier subtotal. The packed
selection formula is background XOR (difference AND mask). The majority
formula is (a AND b) OR (c AND (a OR b)). Each host must supply both
half hours before voting. Packing uses one byte per lane and extraction
uses the original length, including any trailing zeros.

The lookup tables can also be built with integer arithmetic. Write B
for 256 and U for the number with 256 base-B digits all equal to one.
The number I whose big-endian digits are 0 through 255 satisfies
`255 * I = U - 256` by subtracting I from its one-digit left shift.
Masking the high three bits of every digit and shifting right five
gives the distance bands. For meeting slots, intersect I with its
one-bit right shift and clear bit seven in each byte. That bit is
the only possible overlap with the neighboring day.

For a weight step s from 2 through 255, the digits of
`U // (B**s - 1)` are the desired values `i // s`. Expand the reciprocal
as the sum of B raised to the powers −s, −2s and so on. At digit i,
counting from zero at the left, exactly floor(i/s) shifted copies of U
contribute a one. Even the fractional positions have at most 128 ones
each, so there is no carry. Integer division drops the fraction.
Larger steps contribute zero. With step one the full-domain bound
forces all other charges to zero. Nonnegative rates require
`base + 255 // step + 7 * zone + max(fees) <= 255`, which prevents
carry between byte positions during addition.

## Comparison and limits

The packed-column method already uses byte translation, lookup tables
and whole-integer arithmetic. The independent packed rival adds constant
folding, run detection, shared zero banks and staircase construction
from first differences. This implementation uses those shortcut ideas
and builds its own tables. Its main opportunity is retaining intermediate
values when other columns change. It specializes the split to each
operator and needs existing byte columns.

Run `python3 -B check.py trial.py competitor.py` with the reviewed modules.
All five implementations agreed on seeds 1 and 2, reordered jobs, all
cutoffs and nonconstant weight steps, empty and clipped blocks, every
two-slot host and room pattern at every start, and three mixed batches.

In the shared batch each operation receives twelve 512-byte blocks.
All 44 transitions between successive blocks of the same kind change
the output. The table counts full input columns converted to integers
by following the code paths, including the first block.

| Operation | Packed-column method | Independent rival | With reuse |
|---|---:|---:|---:|
| Stencil | 36 | 36 | 14 |
| Rate | 36 | 36 | 14 |
| Meeting | 48 | 48 | 15 |
| Switches | 24 | 24 | 13 |
| Total | 144 | 144 | 56 |

The first three rows pack the fixed group once plus twelve varying
columns. Switches use the previous right bank as the next left.
All 48 result conversions remain. The equal-projection batch changes
all 33 successive inputs of the same kind while preserving their
replies. Only the first three of its 36 blocks need output conversions.
The late-change batch defeats the stored groups by changing their last
bytes. All 144 input conversions return, with extra comparisons.

These counts exclude setup masks, tables, translations, comparisons,
slicing, allocation and release. For instance, the rival also converts
a 512-byte meeting mask, and the shared batch here constructs U from
256 bytes. The step divisor can cost more than division by 255.
An isolated block cannot amortize cross-block storage. Unrelated
columns and long equal prefixes can favor the simpler packed paths.

Worst-case work remains linear in total column bytes plus per-block
setup and replies. Temporary packed values and projected columns take
space proportional to the largest block. The result tuple and zero
banks retain output storage until release. No state survives the call.
