"""Price mosaic strips using the repeating row changes of the chalk line.

A pitch of d strips changes the row by exactly a. A single packed integer
gives all prefix sums within that period, including those needed for the
clip panel. These constants describe digit positions only.
"""

from math import isqrt

# 25 lanes of 19 bits. Multiplying two strings of ones gives 1, 2, ..., 25
# in the low lanes, so subtracting one per lane gives the strip indices.
_DIGIT = (1 << 19) - 1
_LANES = (1 << (19 * 25)) - 1
_ONES = _LANES // _DIGIT
_INDICES = (_ONES * _ONES - _ONES) & _LANES
_QUOTIENTS = 31 * _ONES


def _prefix(n, a, d, table, cycle):
    """Signed row sum. The starting row falls by -a each period."""
    if n <= d:
        return ((table >> (19 * n)) & _DIGIT) - 12 * n
    rounds, tail = divmod(n, d)
    short = (table >> (19 * tail)) & _DIGIT
    # Period offsets are a times 0 through rounds-1, then rounds for the tail.
    return short + rounds * cycle - 12 * n + a * rounds * (n + tail - d) // 2


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, brass, placement), (_, backing, extension) = expr
    glass = placement[7][1]
    drop = -a
    # The first row is at least five. Even nine strips before the zero
    # crossing the row is at most four, so the panel cannot reach this run.
    initial, phase = divmod(b, d)
    if drop * (n - 1) <= phase:
        return n * (brass + initial * glass + (extension[6] if extension else 0))

    # The initial row is 5..10 and each drop is at most half a pitch.
    # For i = 0..24 each shifted height h = b + 12*d + a*i is in [0,23*d).
    # Thus h*d < 2**14. Rounding the reciprocal up introduces error below
    # 1/d, too small to change floor(h/d). A lane product fits in 19 bits.
    heights = (b + 12*d) * _ONES + a * _INDICES
    reciprocal = 16383 // d + 1
    rows = ((heights * reciprocal) >> 14) & _QUOTIENTS
    # Cumulative sums are at most 25*22. Lane j holds the first j rows
    # with 12 added to each. The empty prefix is lane zero.
    table = (rows * _ONES) << 19
    cycle = (table >> (19*d)) & _DIGIT
    net = _prefix(n, a, d, table, cycle)
    first_stone = b // drop + 1
    seconds = n * brass
    if n <= first_stone:
        seconds += glass * net
    else:
        up = _prefix(first_stone, a, d, table, cycle)
        stone = -placement[6][1]
        seconds += glass * up + stone * (up - net)

    centre = -backing[4] // 2
    radius = isqrt(centre * centre - backing[5])
    left = centre - radius
    if n > left:
        right = centre + radius + 1
        before = _prefix(left, a, d, table, cycle)
        if right >= n:
            right, after = n, net
        else:
            after = _prefix(right, a, d, table, cycle)
        # Count the signed rows in the panel with the downhill side reversed.
        if right <= first_stone:
            tiles = after - before
        elif left >= first_stone:
            tiles = before - after
        else:
            tiles = 2 * up - before - after
        seconds += backing[6][1] * (tiles + right - left)

    if extension:
        reach = isqrt(-extension[5])
        # Above reach includes the higher grid boundary. Below negative
        # reach excludes the lower one, since the mark belongs to the row above.
        early = (b - (reach + 1) * d) // drop + 1
        late = (b + reach * d) // drop + 1
        oversized = min(n, early) + max(0, n - late)
        seconds += extension[6] * oversized
    return seconds
