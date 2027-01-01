"""Sum sync penalties outside the tolerance band, then weight the close-ups."""

from math import isqrt


def _five(n, center, rise):
    """Prefix of (center - ceil(rise*x/5)) squared for rise 4 or 8."""
    # Within a cycle the ceilings are 0,1,2,3,4 or 0,2,4,5,7.
    # These two tuples give their prefix sums and sums of squares.
    cycles, tail = divmod(n, 5)
    if rise == 4:
        sums, squares = (0, 0, 1, 3, 6, 10), (0, 0, 1, 5, 14, 30)
    else:
        sums, squares = (0, 0, 2, 6, 11, 18), (0, 0, 4, 20, 45, 94)
    # The first value of cycle j is center - rise*j.
    pairs = cycles * (cycles - 1) // 2
    linear = cycles * center - rise * pairs
    quadratic = cycles * center * center - 2 * rise * center * pairs
    quadratic += rise * rise * pairs * (2*cycles - 1) // 3
    whole = 5*quadratic - 2*sums[5]*linear + cycles*squares[5]
    end = center - cycles*rise
    return whole + end*(tail*end - 2*sums[tail]) + squares[tail]


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, shot, penalty = expr
    tolerance = isqrt(-penalty[5])
    lead = b // d
    ahead = lead - tolerance
    # The first close-up cannot start before frame four. The smallest
    # initial excess is 26 samples, and at most six are lost by frame three.
    if n <= 4:
        answer = 0
        for i in range(n):
            excess = ahead + a*i // d
            answer += excess * excess
        return answer

    # Slip is lead - ceil(rate*x/d). Use strict inequalities at both
    # tolerance edges. Frames inside the band, including ties, cost zero.
    rate = -a
    behind = lead + tolerance
    stop = min(n, (ahead - 1)*d // rate + 1)
    resume = behind*d // rate + 1
    # The 48 and 96 kHz schedules have a period of five. For 44.1 kHz
    # shift the floor to the start of the interval and sum its square once.
    rise = 5*rate // d if rate != 44100 else 0

    def loss(first, end, center):
        if end == first + 1:
            value = center + a*first // d
            return value * value
        if rise:
            value = _five(end, center, rise)
            return value - _five(first, center, rise) if first else value
        return total(end-first, a, center*d + a*first, d, (0, 0, 0, 0, 0, 1, 0, 0, 0, 0))

    score = loss(0, stop, ahead)
    if resume < n:
        score += loss(resume, n, behind)

    # The one or two disjoint shots are ordered. Convert their inclusive
    # integer roots to half-open intervals and add only the excess weight.
    while shot != 1:
        mid = -shot[4]
        span = isqrt(mid*mid - 4*shot[5])
        first = (mid - span) // 2
        if first >= n:
            break
        end = min(n, first + span + 1)
        extra = shot[6] - 1
        if first < stop:
            score += extra * loss(first, min(stop, end), ahead)
        if end > resume:
            score += extra * loss(max(first, resume), end, behind)
        shot = shot[7]
    return score
