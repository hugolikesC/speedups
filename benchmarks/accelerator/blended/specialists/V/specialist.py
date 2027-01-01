"""Sum roll quotes by counting when each additional blank first fits.

If roll zero yields q blanks with r centimetres left, blank q+j first fits
on roll t(j) = ceil((j*d-r)/a). Over n rolls ending at q+h blanks, each
additional blank contributes n-t(j) copies. Thus the total number cut is
n*(q+h) minus the sum of t(1) through t(h). The same counts give overtime
and pallet wrapping charges. Waste is total length less the length cut.
"""

# Thirty base-2**25 digits hold a full period since the length gain a <= 30.
# The two constants have digits 1,1,...,1 and 1,2,...,30 from low to high.
_MASK = (1 << 25) - 1
_ONES = ((1 << 750) - 1) // _MASK
_LEVELS = ((30 << 750) - _ONES) // _MASK
_LOW_BYTES = 255 * _ONES


def _prefix(starts, k):
    """The base is one modulo _MASK, and the digit sum is at most 30*225."""
    return (starts & ((1 << (25 * k)) - 1)) % _MASK


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    rate = expr[1][1]
    packing = expr[2][1]
    per_cm = expr[2][2][1]
    q, r = divmod(b, d)
    last = (a * (n - 1) + b) // d
    length = n * b + a * n * (n - 1) // 2
    h = last - q
    shift = -rate[5]
    if h <= 1:
        # At most eleven blanks per roll, so every roll fits a bag. The
        # first increase occurs by roll eight, no later than overtime.
        pieces = n * last - ((d - r + a - 1) // a if h else 0)
        cost = rate[6] * pieces + per_cm * (length - d * pieces)
        if n > shift:
            cost += (rate[7] - rate[6]) * last * (n - shift)
        return cost + n * packing[6]

    # Compute all thirty t(j) in one integer. For each numerator z from
    # j*d+a-1-r, 0 < z <= 2729 and z*a < 2**17. Rounding the reciprocal up
    # adds less than 1/a to z/a, too little to change its floor. Each quotient
    # fits in eight bits (at most 225), so products stay within 25 bits.
    numerators = d * _LEVELS + (a - 1 - r) * _ONES
    reciprocal = ((1 << 17) - 1) // a + 1
    starts = ((numerators * reciprocal) >> 17) & _LOW_BYTES

    if h <= 30:
        skipped = _prefix(starts, h)
    else:
        # t(j+a) = t(j)+d. Whole periods add an arithmetic progression.
        periods, tail = divmod(h, a)
        skipped = periods * _prefix(starts, a) + _prefix(starts, tail)
        skipped += d * periods * (a * (periods - 1) + 2 * tail) // 2
    pieces = n * last - skipped
    cost = rate[6] * pieces + per_cm * (length - d * pieces)

    if n > shift:
        # The regular shift covers at most 28 rolls, fewer than one period.
        peak = (a * (shift - 1) + b) // d
        regular = shift * peak - _prefix(starts, peak - q)
        cost += (rate[7] - rate[6]) * (pieces - regular)

    level = 1 - packing[5]
    if last < level:
        return cost + n * packing[6]
    start = (level * d - b + a - 1) // a
    cost += start * packing[6]
    bulky = packing[7]
    if bulky[0] == "if":
        level = 1 - bulky[5]
        if last < level:
            return cost + (n - start) * bulky[6]
        end = (level * d - b + a - 1) // a
        cost += (end - start) * bulky[6]
        start, bulky = end, bulky[7]

    # First pallet level <= 32 and q >= 5. Including its own start in
    # this prefix adds zero copies because t(level-q) equals start.
    before = start * level - _prefix(starts, level - q)
    return cost + (n - start) * bulky[1] + (pieces - before) * bulky[2][1]
