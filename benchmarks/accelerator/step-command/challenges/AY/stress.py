"""Closed answers for affine schedules with large cancelling products."""

from math import comb


def _upper():
    bound = 2**63 - 1
    steps, start = divmod(bound, 9224)
    state = (start, start - 1, -55)
    step = ((1, 0, 0, 9224), (0, 1, 0, 9224),
            (1000000, -1000000, 0, -999999))
    return "upper", state, (step,), steps, (bound, bound - 1, 1)


def _reflected():
    # The sum changes sign every tick. The difference falls by 20000.
    bound = 2**63
    steps, start = divmod(bound, 10000)
    state = (1 - start, start, 0)
    step = ((0, -1, 0, -10000), (-1, 0, 0, 10000),
            (-999983, -999983, 0, 999980))
    return "reflected", state, (step,), steps, (-bound, bound - 1, -3)


def _quadratic():
    # The difference of the two totals always exceeds the rate by one.
    n = 10**15
    state = (4, 2, -3, -19)
    step = ((1, 0, 0, 0, 2), (1, 1, 0, 0, 0), (1, 0, 1, 0, -2),
            (-1000000, 1000000, -1000000, 1, -999999))
    answer = (4 + 2 * n, n * n + 3 * n + 2, n * n + n - 3, n - 19)
    return "quadratic", state, (step,), n, answer


def _tower():
    # Fourteen successive scaled prefix sums, their last counter's
    # negative companion and a reading of the invariant sum.
    n = 10**15 - 1
    scale = 1000000
    state = (0,) * 14 + (-1, 37)
    levels = tuple(
        tuple(int(j == i) + scale * int(j + 1 == i) for j in range(16))
        + (scale if i == 0 else 0,)
        for i in range(14)
    )
    companion = (0,) * 12 + (-scale, 0, 1, 0, 0)
    reading = (0,) * 13 + (scale, scale, 0, scale - 9)
    step = levels + (companion, reading)
    totals = tuple(scale**k * comb(n, k) for k in range(1, 15))
    answer = totals + (-1 - totals[-1], -9)
    return "tower", state, (step,), n, answer


def _reset():
    # Before the third step, the first two fields are 3b+1 and 2b.
    m = 1000000
    state = (900000, 600000, 17)
    schedule = (
        ((m, 0, 0, 3), (0, m, 0, 2), (0, 0, 1, 0)),
        ((m, 0, 0, 1), (0, m, 0, 0), (0, 0, 1, 0)),
        ((666666, -999999, 0, -666665), (0, 1, 0, 0), (-2, 3, 1, 0)),
        tuple((0, 0, 0, value) for value in state),
    )
    b = 300000 * m * m + m
    return "reset", state, schedule, 3, (1, 2 * b, 15)


def _balanced():
    # Every field receives the same increment. The two half sums retain
    # their initial difference even after the counters grow large.
    m = 1000000
    n = 7
    state = (m,) * 3 + (-m,) * 3
    weights = (m - 1,) * 3 + (1 - m,) * 3
    step = tuple(tuple(w + int(i == j) for j, w in enumerate(weights)) + (0,)
                 for i in range(6))
    answer = tuple(x + n * 6 * m * (m - 1) for x in state)
    return "balanced", state, (step,), n, answer


def _shear():
    # The first two steps are exact inverses. The remaining update
    # accumulates the old first field and then increments it.
    n = 10**15 - 2
    q = n // 3
    state = (7, -5)
    schedule = (
        ((1, 1000000, 0), (0, 1, 0)),
        ((1, -1000000, 0), (0, 1, 0)),
        ((1, 0, 1), (1, 1, 0)),
    )
    return "shear", state, schedule, n, (7 + q, -5 + 7 * q + comb(q, 2))


def _reversible():
    # Conjugate a reflection by seven alternating shears. Two periods
    # give the identity, despite the large entries in a single period.
    m = 1000000
    upper = ((1, m, 0), (0, 1, 0))
    lower = ((1, 0, 0), (m, 1, 0))
    forward = (upper, lower) * 3 + (upper,)
    reverse = tuple(((1, -s[0][1], 0), (-s[1][0], 1, 0))
                    for s in reversed(forward))
    reflection = ((-1, 0, 37), (0, 1, 0))
    schedule = forward + (reflection,) + reverse
    state = (41, -29)
    return "reversible", state, schedule, 10**15 - 10, state


def cases():
    return (_upper(), _reflected(), _quadratic(), _tower(),
            _reset(), _balanced(), _shear(), _reversible())
