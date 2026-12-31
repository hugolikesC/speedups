"""Closed arithmetic controls for repeated affine counter updates."""

from math import comb


def _upper():
    # A complete pair adds 18447 to x and subtracts 23 from y.
    # Choose the first leg's increment to consume the exact remainder.
    x, y = 173291, -926701
    target = 2**63 - 1
    pairs, first = divmod(target - x, 18447)
    steps = (
        ((0, 1, 47), (1, 0, first)),
        ((0, 1, 18447 - first), (1, 0, -70)),
    )
    return ("upperedge", (x, y), steps, 2 * pairs + 1,
            (y - 23 * pairs + 47, target))


def _lower():
    # The amounts deducted run from 65536 through 2**32 inclusive.
    steps = (((1, 0, 1), (-1, 1, 0)),)
    ticks = 2**32 + 1 - 65536
    return ("loweredge", (65536, 32768), steps, ticks, (2**32 + 1, -(2**63)))


def _stack(ticks):
    start = (501217, -83929, 702431, -1105, 937, -2453, 87, 888888,
             -40233, 7117, 843, 29514, -2152, 5331, -740, -32769)
    bias = tuple(3 * i - 13 for i in range(16))
    # The linear part is identity minus twice the lower shift.
    step = tuple(
        tuple(1 if j == i else -2 if j == i - 1 else 0 for j in range(16))
        + (bias[i],)
        for i in range(16)
    )
    expected = tuple(
        sum((-2)**k * (comb(ticks, k) * start[i-k]
                       + comb(ticks, k+1) * bias[i-k])
            for k in range(i+1))
        for i in range(16)
    )
    return "stackedtotals", start, (step,), ticks, expected


def _settlement(periods):
    # The first carry posts once. Each later posting uses the reset value.
    start = (-720193, 64112, -45, 1234)
    units, fee, total, carry = start
    steps = (
        ((1, 0, 0, 0, 5), (0, 1, 0, 0, 0),
         (-1, 1, 1, 1, 0), (1, -1, 0, 0, 8)),
        ((1, 0, 0, 0, 0), (0, 1, 0, 0, 2),
         (3, 0, 1, 1, 0), (0, 0, 0, 1, 0)),
        ((1, 0, 0, 0, -2), (0, 1, 0, 0, 0),
         (0, 0, 1, 0, 0), (0, 0, 0, 0, -17)),
    )
    postings = periods + 1
    final_total = (total + carry - 17 * periods + postings * (3 * units + 23)
                   + 9 * periods * postings // 2)
    expected = (units + 3 * periods + 5, fee + 2 * postings, final_total,
                units - fee + periods + 8)
    return "settlement", start, steps, 3 * periods + 2, expected


def _balanced(ticks):
    # Both vectors have zero second difference, so the large common
    # adjustment vanishes at every step even as matrix entries grow.
    start = (-703417, 81215, 865847)
    drift = (5, 11, 17)
    step = tuple(
        tuple(k + int(i == j) for j, k in enumerate((499999, -999998, 499999)))
        + (drift[i],)
        for i in range(3)
    )
    expected = tuple(x + ticks * v for x, v in zip(start, drift))
    return "balancedrates", start, (step,), ticks, expected


def _rotation(ticks):
    bins = (521301, -13847, 922113, -615412, 7128)
    balance = -977013
    rotate = tuple(tuple(int(j == (i + 1) % 5) for j in range(5)) + (0, 0)
                   for i in range(5))
    steps = tuple(rotate + ((p - 7, 0, 2 * p - 11, 0, 0, 1, p * p - 100),)
                  for p in range(16))
    # Every phase sees every bin in each position once per 80 ticks.
    cycles, tail = divmod(ticks, 80)
    balance_end = balance + cycles * (72 * sum(bins) - 1800)
    balance_end += sum(
        (i % 16 - 7) * bins[i % 5] + (2 * (i % 16) - 11) * bins[(i + 2) % 5]
        + (i % 16)**2 - 100
        for i in range(tail)
    )
    offset = ticks % 5
    expected = bins[offset:] + bins[:offset] + (balance_end,)
    return "rotatingbins", bins + (balance,), steps, ticks, expected


def cases():
    open_batch = (
        "openbatch", (17, -29, 53),
        (
            ((0, 1, 0, 5), (1, 0, 0, -8), (1, -1, 1, 11)),
            ((0, 1, 0, -7), (1, 0, 0, 4), (-1, 2, 1, -17)),
            ((1, 0, 0, 3), (0, 1, 0, -1), (0, 0, 0, 12)),
        ),
        2, (2, -20, 135),
    )
    quarter_turn = (
        "quarterturn", (91, -35, 47, -83),
        (((0, -1, 0, 0, 6), (1, 0, 0, 0, -4),
          (0, 1, 1, 0, 12), (0, 0, 2, 1, -9)),),
        5, (41, 87, 76, 802),
    )
    horizon = 10**15
    return (open_batch, quarter_turn, _upper(), _lower(), _stack(horizon),
            _settlement(horizon // 3 - 1), _balanced(horizon - 1),
            _rotation(horizon - 17))
