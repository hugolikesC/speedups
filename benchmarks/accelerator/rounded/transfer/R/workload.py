"""Price protective film for a series of padded rectangular 3D prints.

Each replica adds a little more padding on all six faces. The cutter
rounds each outer dimension up to a tenth of a millimetre. Charge for
the six rectangular panels in microdollars, excluding overlaps and trim.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = 100000  # nanometres per cutter step
    a = 2 * rng.randint(25, 510)  # two opposite layers grow together
    height = rng.randint(8000000, 50000000)
    b = height + d - 1  # floor division now rounds the height up
    width_extra = rng.randint(20, 100)
    length_extra = rng.randint(110, 240)

    # Integral offsets in cutter steps make the three rounded sides
    # y, y + width_extra and y + length_extra, even at an exact fit.
    # One cent per square centimetre is one microdollar per grid square.
    rate = rng.randint(1, 8)
    fixed = 2 * rate * width_extra * length_extra
    linear = 4 * rate * (width_extra + length_extra)
    c = (fixed, 0, linear, 0, 0, 6 * rate, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    # Recover the two offsets from their sum and product.
    rate = c[5] // 6
    span = c[2] // (4 * rate)
    product = c[0] // (2 * rate)
    gap = isqrt(span * span - 4 * product)
    width_offset = d * ((span - gap) // 2)
    length_offset = d * ((span + gap) // 2)
    initial = b - d + 1

    total = 0
    for x in range(n):
        raw = initial + a * x
        height = -(-raw // d)
        width = -(-(raw + width_offset) // d)
        length = -(-(raw + length_offset) // d)
        total += 2 * rate * (width * length + length * height + height * width)
    return total
