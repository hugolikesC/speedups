"""Sum a vent calibration series by counting steps of the descending sweep.

With b = (A+1)*d - 1 and v = -a in {1, 2}, the signed displacement is
A - floor(v*x/d). Step j starts at T(j) = ceil(j*d/v). The idle interval
of the second gauge and the optional reference readings each occupy one
block. Travel reverses at the reference, so two triangular sums suffice.
"""

from math import isqrt


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, record, travel), gauge = expr
    start = b // d
    ends = -record[4]

    # The first two settings coincide and exceed every tolerance.
    # When n <= 2 and the endpoints sum to n-1, every trial is lit.
    if n <= 2 and ends == n - 1:
        return n * (record[6] + travel[1] * start + gauge[6])

    # The lamp test encodes its inclusive endpoints by their sum and product.
    span = isqrt(ends * ends - 4 * record[5])
    lit = span + 1
    if ends + span >= 2 * n:  # Also allow a prefix of an existing series.
        lit = max(0, n - (ends - span) // 2)
    seconds = n * record[7] + lit * (record[6] - record[7])

    speed = -a
    steps = speed * (n - 1) // d
    last = start - steps

    # Begin with n copies of the final distance. Each completed drop
    # j from 1 through start reduced the distance by one, so add T(j)
    # for the preceding trials. Later drops increased it, so subtract
    # their T(j) values. Sum the signed indices before scaling by d.
    weight = steps * (steps + 1) // 2
    if last < 0:
        weight = start * (start + 1) - weight
    adjustment = d * weight
    if speed == 2:
        # With odd d each odd j needs one extra unit before division by 2.
        if d & 1:
            odds = (steps + 1) // 2
            if last < 0:
                odds = 2 * ((start + 1) // 2) - odds
            adjustment += odds
        adjustment //= 2
    seconds += travel[1] * (n * abs(last) + adjustment)

    tolerance = isqrt(-gauge[5])
    if last > tolerance:
        return seconds + n * gauge[6]

    if last < -tolerance:
        # All levels inside the band were completed. Its odd number of
        # levels spans (2*tolerance+1)*d/speed trials, rounded up when
        # the first step is even and down when odd. Zero is a single
        # level starting at step 'start', with the same rounding rule.
        inside = (2 * tolerance + 1) * d
        if speed == 2:
            inside = (inside + ((start - tolerance + 1) & 1)) // 2
        seconds += (n - inside) * gauge[6]
        if gauge[7]:
            width = d if speed == 1 else (d + ((start + 1) & 1)) // 2
            seconds += width * gauge[7][6]
        return seconds

    # Partial band. Only the initial trials need a second gauge.
    offset = b + speed - d  # start*d plus the ceiling adjustment
    seconds += (offset - tolerance * d) // speed * gauge[6]
    if last <= 0 and gauge[7]:
        zero_end = n if last == 0 else (offset + d) // speed
        seconds += gauge[7][6] * (zero_end - offset // speed)
    return seconds
