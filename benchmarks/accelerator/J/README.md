# Sheet estimates for package labels

A print desk quotes batches of 500 identical labels. Each frame lists sizes
in request order. The ordinary stream mixes eight popular stock sizes with
custom work. The adverse stream has mostly distinct bespoke sizes. There
are no changing settings.

An item packs width in the upper 16 bits and height in the lower 16 bits,
both in tenths of a millimetre. The printable area is 198 by 278 mm.
Horizontal rows can rotate independently by 90 degrees. Labels in a row
share one orientation. Leave 2 mm between labels and between rows. No gap
is needed at an outer edge. Other nesting patterns are outside this model.

`score` returns the greatest yield on one sheet. `post` rounds the required
sheet count up, adds two setup sheets and rounds up to whole packs of five.
Nonpositive or oversized dimensions that cannot be printed give zero yield
and a final answer of −1. For 58 by 98 mm labels, using zero, one or two
tall rows gives 8, 9 or 8 labels. Nine per sheet needs 56 production sheets.
With setup and packs the desk withdraws 60.

## Fewer row choices

Add one gap to each dimension of a label and the sheet. In tenths of a
millimetre the sheet now measures 2000 by 2800. Call the smaller and larger
label pitches `x` and `y`. A tall row holds `a = 2000 // x` labels. A short
row holds `b = 2000 // y`. With `t` tall rows the best yield is

`C(t) = t*a + b*floor((2800 - t*y)/x)`.

The direct calculation checks every feasible `t` when both orientations
fit and their yields per row differ. The specialist reduces this search.
Let `g = gcd(a,b)`, `p = b/g` and `D = a*x - b*y`. Substituting `t+p` gives

`C(t+p) = t*a + b*floor((2800 - t*y + D/g)/x)`.

Thus each residue class modulo `p` improves or stays level in one direction.
It suffices to check the last `p` counts for positive `D` or the first `p`
otherwise. They all fit since `p <= b <= 2800 // y`. Equal row yields
favour short rows. If a rotated row cannot fit, only tall rows matter.

## Stop at the observable answer

For periods above two, the specialist visits candidates in decreasing order
of the upper bound `floor((2800*b + t*D)/x)`. This bound allows a fractional
short row before rounding yield down to an integer. Given a feasible quote
of `s` sheets, saving one pack requires making 500 labels on `s - 7`
production sheets. If even the bound falls short, the quote is final.
For 13 by 64 mm labels the first layout yields 54 and the bound is 55.
Both give 15 sheets. The exact maximum can remain unknown to the specialist.

A general runtime could cache the composed result for repeated arguments
and accept a proven score bound from a search procedure. With a monotone
output transform it can stop when the feasible and optimistic scores map
to the same result. This needs a bound valid for every remaining choice
and a caller that only observes the final result. The bound and monotonicity
must follow from the calculation. Sampled outputs alone cannot prove them.

## Checks and costs

Run `python3 -B check.py` with Python 3.10 or later. It checks direct answers,
independently counts physical fits with explicit gaps, and checks saved
results. The row counts below include each distinct input once where both
orientations fit with different yields per row. The specialist column is
an upper bound before pack-based stopping.

| Seed and stream | Items | Distinct | Eligible | Direct row choices | Specialist limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 ordinary | 5419 | 1610 | 771 | 2256 | 965 |
| 1 adverse | 5281 | 5260 | 3993 | 13501 | 5176 |
| 2 ordinary | 5319 | 1589 | 730 | 2132 | 899 |
| 2 adverse | 5406 | 5379 | 4079 | 13807 | 5314 |

The cache lives for one job and uses space proportional to the distinct
inputs. A mostly unique stream pays for cache entries it rarely reuses.
The counts omit lookups, integer arithmetic, allocation and output assembly.
They give no elapsed-time comparison.
