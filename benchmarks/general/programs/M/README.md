# Many translated scores from one integer product

When many outputs use the same weights at different offsets, the products
for each offset can be accumulated in a separate digit of a large integer.
The implementation uses exact integer arithmetic, including for negative
prices. It requires only Python 3.10+ and its standard library.

## Jobs

Call `direct(payload)`, `strong(payload)` or `optimized(payload)`. Each
returns a tuple of all integer results. The arguments are immutable tuples.

* `("cost", prices, power, starts)` gives the cost of running a fixed power
  cycle at each supplied start, in order. The arrays contain integer samples
  on the same time grid. Each requested cycle must fit. The daily job
  considers every start. The weekly job has only a few permitted shifts.
* `("journey", leg_a, leg_b)` gives the number of pairs of independently
  observed journey legs totaling each minute from zero through the largest
  possible total. Both samples are nonempty and use nonnegative integer
  minutes. The full distribution must fit in memory.
* `("patch", width, image, w, patch)` gives squared pixel differences summed
  over every valid placement, in row-major order. Both rectangular arrays
  are nonempty row-major grayscale bytes with the indicated positive widths.
  The patch must fit inside the image.

```python
from trial import optimized

job = ("cost", (2, -1, 3), (4, 5), (0, 1))
assert optimized(job) == (3, 11)
```

## Reusing translated products

For vectors `a` and `b` of lengths `n` and `m`, multiply the polynomial
with coefficients `a` by the one with coefficients `reversed(b)`.
Coefficient `s + m - 1` equals the dot product of `b` with `a` starting
at `s`, treating out-of-range samples as zero. In the example, multiplying
`2 - x + 3x²` by `5 + 4x` gives coefficients `(10, 3, 11, 12)`. The two
interior coefficients answer the job. This tiny example uses the scalar
fallback in practice.

For journeys, reversing the second histogram before correlation gives
the full convolution, including unequal lengths. For images, zeros between
patch rows give the image stride. Horizontal prefix sums of squared pixels
and vertical running totals provide every window's squared norm. Combining
both norms with minus twice the dot product gives each squared error.

Evaluate both polynomials at a power of two `B`. With absolute input bounds
`X` and `Y`, every coefficient has magnitude at most `min(n,m) X Y`.
Choose the smallest supported field width of 8, 16, 32 or 64 bits covering
that bound and both inputs. Reserve a sign bit if either input contains
a negative value. For bytes the bound is 255.

For signed data let `M` contain `B/2` in every field. Flipping the top bit
of each signed field makes its unsigned value `v + B/2`. Subtracting `M`
from the whole packed integer gives the exact signed polynomial value.
After multiplying, add an output-length `M`. Every resulting coefficient
now lies in `[0,B)`, so flipping the top bits back yields the signed
answers without cross-field carries. All formats use explicit little-endian
ordering. Plain bytes can be spread directly into unsigned fields.

## Costs and controls

Direct uses the defining sums, pair enumeration and pixel differences.
Strong uses `sum(map(mul, ...))` over contiguous slices for tariffs and
the zero-padded image stencil. It shares the norm calculation. For journeys
it counts observed durations and weights only distinct pairs.

Optimized includes all preparation, range discovery, packing, multiplication,
unpacking and output selection on each call. With `q` requested scores and
`w` bits per field, the packed path takes linear setup and extraction in
`n + m + q` plus multiplication of `wn`- and `wm`-bit integers. It needs
linear temporary storage, in addition to application-specific arrays.
The number of scalar terms is `qm` for valid placements or `nm` for the
whole convolution. Use scalar dot products for at most `6(n + m)` terms
or when a field would exceed 64 bits. This heuristic can misjudge
sparse histograms or scattered requests. The method needs a batch of
translations and an additive product score.

Run `python3 -B check.py` for the four jobs with seeds 1 and 2, randomized
signed and clipped products, word-width boundaries, repeated offsets,
image boundaries and the arbitrary-integer fallback.
