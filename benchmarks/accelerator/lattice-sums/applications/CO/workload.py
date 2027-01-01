"""Score the width error of a synthetic knitted sleeve over n rows.

A pattern editor adds one stitch at each edge whenever the ideal increase
per edge reaches the next half stitch. The ideal increase on row x is
(rate*x + carry) hundredths of a stitch. Whole stitches already present at
the start cancel from the error. Floor division by 100 gives y. Adding 50
before division gives the chosen count z, with ties rounded upward.

The sleeve is symmetric, so the full width error is twice the edge error.
Sum its square in hundredths of a stitch squared. This fit score charges
double for a shortfall because the designer prefers a little extra ease.
At an exact half stitch the extra pair goes in and the lower charge applies.
"""

from random import Random


def _charge(rate, offset, weight):
    # weight * (rate*x + offset - 100*y)**2, including both edges in weight.
    return (weight * offset * offset, 2 * weight * rate * offset,
            -200 * weight * offset, weight * rate * rate,
            -200 * weight * rate, 10000 * weight, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    rate = rng.randint(5, 40)
    # Anchor a half-stitch at a chosen row in the first hundred. Only the
    # fractional part of the target at the start of this section matters.
    anchor = rng.randrange(100)
    carry = (50 - rate * anchor) % 100
    # Each 100 rows visit a full grid of residues spaced by gcd(rate, 100).
    # That spacing is at most 25, giving at least two values on either side.
    left = (rate, carry, 100)
    right = (rate, carry + 50, 100)

    # A remainder below 50 gives z=y. Otherwise z=y+1, so subtract
    # one stitch from the signed edge error before squaring.
    low = _charge(rate, carry, 8)
    high = _charge(rate, carry - 100, 4)
    return n, left, "==", right, low, high


def direct(n, left, rel, right, yes, no):
    """Accumulate the two fit charges as the fractional target advances."""
    rate, remainder, unit = left
    half = right[1] - remainder
    # The coefficient of y squared includes the conversion to full width.
    narrow = yes[5] // (unit * unit)
    wide = no[5] // (unit * unit)
    total = 0
    for _ in range(n):
        if remainder < half:
            total += narrow * remainder * remainder
        else:
            excess = unit - remainder
            total += wide * excess * excess
        remainder = (remainder + rate) % unit
    return total
