# Skip intervals that cancel in every answer

This experiment computes an ordered batch of integer results. Each result
is a constant plus weighted sums over half-open intervals of one data
source. The optimized method uses the signs of the weights to find exactly
which additive terms can affect an answer. No index survives the call.

## Applications

* **Signal.** Apply integer filter taps to successive windows of squared
  audio samples. A request is `(start, width, stride, taps)`. Tap `j`
  weights the energy of the window beginning at `start + j * stride`.
  The first batch uses transient filters with zero total weight. The
  adverse batch uses overlapping smoothing filters with mixed signs.
* **Book.** Compare the byte sizes of two HTML exports drawn from an
  ASCII paragraph catalog. Each layout lists ordered paragraph ranges.
  Escape both quote characters, ampersands and angle brackets, wrap each
  paragraph in `<p>...</p>` and append one newline. Repetitions count.
* **Trail.** Compare itineraries made of stretches of a surveyed polyline.
  A pair of point indices includes both endpoints and can run backwards.
  Join successive stretches by straight connectors. Each edge and connector
  contributes the floor of its Euclidean length. Reversing a stretch keeps
  its internal length but can change the connectors.

Payloads are `(kind, data, requests)` with kind `"signal"`, `"book"` or
`"trail"`. A book or trail request contains the old and new layouts or
itineraries. The returned tuple contains every filter result or new-minus-old
difference in request order. Use valid indices and nonnegative window widths
and strides. Only the batch in the current call is visible.

## Worked example

```python
from trial import direct, strong, optimized

p = ("signal", (2, 3, 4, 5), ((0, 3, 1, (-1, 1)),))
assert direct(p) == strong(p) == optimized(p) == (21,)
```

The two windows share samples 3 and 4. Their contributions disappear, so
only the squares of 2 and 5 are needed. The strong control visits all four
samples once. The optimized method visits two.

## What the comparison includes

`direct` processes the original requests independently. `strong` builds
a prefix index only at requested boundaries and evaluates the union of
the ranges just once. It skips uncovered gaps. Both indexed methods build
their ranges and compute any connector offsets inside the call.

`optimized` turns a range [a, b) of weight w into two events, +w at a
and −w at b. At each position it tracks a separate running coefficient
for each answer. A span can be skipped exactly when every coefficient
is zero. Opposite weights in different answers must stay separate.

One prefix total over the remaining spans suffices. At an event of
change d, subtract d times that prefix from the event's answer. The two
events of a range therefore contribute w times the difference of its
prefixes. Removing skipped spans preserves every answer by the zero
coefficient test. If no individual request mixes signs, cancellation is
impossible and the method uses the strong control directly.

With R nonempty ranges, B distinct endpoints and Q answers, the strong
control builds its index in expected O(R + B log B) work. The signed sweep
sorts 2R events in O(R log R) work. Both use O(R + Q) storage plus temporary
span slices and the actual reduction cost. The signed sweep helps when the
saved measurements pay for event construction, sorting and coefficient
updates. It needs pure additive measurements and exact arithmetic. Rounding
partial sums, observing intermediate writes or requesting each raw total
separately can prevent cancellation.

## Checks

Run `python3 -B check.py` with Python 3.10 or newer. It checks `cases(1)`
and `cases(2)`, random inputs, boundaries, duplicates and saved replies. Separate
oracles render the markup, expand the itineraries and sum squared samples.
A position-by-position check also verifies that the indexed methods never
revisit a reduced position.

| Inputs reduced by strong / optimized | Seed 1 | Seed 2 |
|---|---:|---:|
| Transient samples | 14,373 / 436 | 14,783 / 513 |
| Paragraphs | 1,482 / 117 | 1,478 / 118 |
| Trail edges | 2,874 / 52 | 2,869 / 49 |
| Smoothing samples | 3,884 / 3,884 | 3,872 / 3,872 |

The edge counts exclude the 24 connector distances computed by both
methods per trail batch. These are work counts. The smoothing taps are
`(-3, 12, 17, 12, -3)`. The two negative taps together cannot offset even
the smallest positive tap. The signed sweep saves no sample reductions
and still pays its planning costs.
