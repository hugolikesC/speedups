"""Sum the stage light's miss using its exact drift per second.

For z = y - radius, the positive miss is z and the negative miss squared
is (z + 2*radius)**2. Exactly d frames later z changes by a. Thus only
one second of prefix moments is needed, plus the short gain transition.
"""

# Store frames 0..38 as 39 base-2**22 digits, least significant first.
# These are geometric sums of 1 and j times base**j, independent of inputs.
_MASK = (1 << 22) - 1
_ONES = ((1 << (39 * 22)) - 1) // _MASK
_INDEX = ((38 << (39 * 22)) - _ONES + 1) // _MASK
_SIX = 63 * _ONES
_PREFIX = _ONES << 22


def _area(n, offset, a, d, first, second, linear, square, curvature):
    """Sum (z + offset)**2 over whole seconds and one partial second."""
    q, r = divmod(n, d)
    tail = offset + a * q
    last = tail - a
    # Whole second i adds offset + i*a to every first-second sample.
    # Sum its square using the sums of i and i*i for 0 <= i < q.
    base = q * (square + (offset + last) * linear + d * offset * last)
    base += curvature * q * (q - 1) * (2*q - 1) // 6
    shift = 22 * r
    return (base + ((second >> shift) & _MASK)
            + tail * (2 * ((first >> shift) & _MASK) + r * tail))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    weight = expr[1]
    # Read the literal in (y + radius) from the negative branch.
    radius = expr[2][7][6][1][2]
    c = b - radius * d
    wide = weight[6]
    if n <= 6:  # Earliest cue is frame 6.
        score = 0
        for _ in range(n):
            z = c // d
            score += z * z
            c += a
        return wide * score

    # The transition ends by frame 39. Throughout frames 0..38,
    # 34 <= c+a*x <= 1259, so z is positive and at most 41.
    # Multiply by ceil(65536/d) in parallel. Products fit 22 bits.
    # The rounding error is below 1259/65536 < 1/d, hence floors are exact.
    raw = c * _ONES + a * _INDEX
    z = ((raw * (65535 // d + 1)) >> 16) & _SIX

    # Each set bit selects all six bits of its own digit. Summing the
    # shifted selections squares every digit without cross products.
    sq = z & ((z & _ONES) * 63)
    sq += (z & (((z >> 1) & _ONES) * 63)) << 1
    sq += (z & (((z >> 2) & _ONES) * 63)) << 2
    sq += (z & (((z >> 3) & _ONES) * 63)) << 3
    sq += (z & (((z >> 4) & _ONES) * 63)) << 4
    sq += (z & (((z >> 5) & _ONES) * 63)) << 5

    # Digit k contains S(k), the sum of the first k squares, k <= 39.
    # Even all 39 prefix sums together are below 22 bits.
    second = sq * _PREFIX
    cue = -weight[5]
    if n <= cue:
        return wide * ((second >> (22*n)) & _MASK)
    after = weight[7]
    if type(after) is int:
        close = after
        discount = (close - wide) * ((second >> (22*cue)) & _MASK)
    else:
        end = -after[5]
        close = after[7]
        step = after[6][2][1]  # Coefficient of (x - cue) in the ramp.
        # Each gain increment at k requires subtracting step*S(k) from
        # a uniform final gain. Modulo base-1 adds the selected digits.
        width = (n if n < end else end) - cue
        terms = (second >> (22*(cue+1))) & ((1 << (22*width)) - 1)
        discount = step * (terms % _MASK)
        if n < end:
            return (wide + step * width) * ((second >> (22*n)) & _MASK) - discount
    if n <= 39:
        return close * ((second >> (22*n)) & _MASK) - discount

    first = z * _PREFIX
    linear = (first >> (22*d)) & _MASK
    square = (second >> (22*d)) & _MASK
    curvature = d * a * a
    # The first frame with c+a*x < d ends the positive charges.
    # Negative charges start only when b+a*x is strictly below -radius*d.
    stop = (c - d) // -a + 1
    score = _area(n if n < stop else stop, 0, a, d, first, second,
                  linear, square, curvature)
    start = (b + radius*d) // -a + 1
    if n > start:
        score += _area(n, 2*radius, a, d, first, second, linear, square, curvature)
        score -= _area(start, 2*radius, a, d, first, second, linear, square, curvature)
    return close * score - discount
