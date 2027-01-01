"""Quote a series of square sample tiles in cents.

The first side length is measured in decimetres. Each successive tile
is one decimetre wider. The studio charges a fixed fee per tile plus
a glazing rate per square decimetre of the top face.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_side = rng.randint(1, 10)
    tile_fee = rng.randint(15, 90)
    glaze_rate = rng.randint(2, 9)
    return first_side, n, tile_fee, glaze_rate


def total(first_side, span, tile_fee, glaze_rate, /):
    cents = 0
    for side in range(first_side, first_side + span, 1):
        cents += tile_fee + glaze_rate * side**2
    return cents


def check(first_side, span, tile_fee, glaze_rate, /):
    # The squares below k sum to k*(k-1)*(2*k-1) divided by six.
    # Subtract the area before the first tile from the full prefix.
    stop = first_side + span
    full = stop * (stop - 1) * (2 * stop - 1) // 6
    before = first_side * (first_side - 1) * (2 * first_side - 1) // 6
    return span * tile_fee + (full - before) * glaze_rate
