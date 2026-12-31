"""Closed-form controls for signed counters under periodic affine updates."""

from math import comb


def _cascade(ticks):
    # Negate the sum of each counter and its left neighbour.
    # The shift vanishes at power 16, leaving a finite binomial sum.
    state = tuple((i + 1) * (-1 if i % 2 else 1) for i in range(16))
    step = tuple(tuple(-1 if j == i or j == i - 1 else 0 for j in range(17))
                 for i in range(16))
    sign = -1 if ticks % 2 else 1
    expected = tuple(sign * sum(comb(ticks, j) * state[i - j] for j in range(i + 1))
                     for i in range(16))
    return "cascade", state, (step,), ticks, expected


def _mirror(ticks):
    # A squares to the identity and fixes any pair of equal entries.
    # One full pair translates both fields by 1703. An odd suffix
    # multiplies the large common displacement by opposing coefficients.
    a = 999999
    step = ((a, 1 - a, 0), (a + 1, -a, 0))
    translated = ((a, 1 - a, 1703), (a + 1, -a, 1703))
    size = 1000000
    shift = (ticks // 2) * 1703
    first = (2 * a - 1, 2 * a + 1) if ticks % 2 else (1, -1)
    expected = tuple(shift + value * size for value in first)
    return "mirror", (size, -size), (step, translated), ticks, expected


def _phases(ticks):
    # With the alternating sign removed, phase j adds j+1 to the
    # current counter and the old counter to the running balance.
    schedule = tuple(((-1, 0, -(j + 1) if j % 2 == 0 else j + 1),
                      (1 if j % 2 == 0 else -1, 1, 0)) for j in range(16))
    periods, rest = divmod(ticks, 16)
    counter = 3 + 136 * periods
    balance = -7 + periods * (16 * 3 + 680) + 16 * 136 * comb(periods, 2)
    balance += rest * counter + comb(rest + 1, 3)
    counter += comb(rest + 1, 2)
    return "phases", (3, -7), schedule, ticks, (-counter if rest % 2 else counter, balance)


def cases():
    horizon = 10**15
    high = 2**63 - 1
    pairs, start = divmod(high, 18447)
    return (
        # The first two visits give (9, 2) and (0, 6).
        ("quarterturn", (5, -7), (((0, -1, 2), (1, 0, -3)),), 3, (-4, -3)),
        # The first two steps undo each other. Reset, then run the first again.
        ("undo", (12, -7, 19),
         (((0, 1, 0, 0), (-1, 0, 0, 0), (1, -1, 1, 7)),
          ((0, -1, 0, 0), (1, 0, 0, 0), (1, 1, 1, -7)),
          ((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 0))),
         4, (7, -12, 12)),
        # Every pair adds 32768. The initial value fills the low 15 bits.
        ("upper", (32767,), (((-1, -16384),), ((-1, 16384),)),
         2 * (2**48 - 1), (high,)),
        # Reach the upper endpoint, then negate and subtract one.
        ("lower", (start,), (((-1, -1),), ((-1, 18446),)),
         2 * pairs + 1, (-(2**63),)),
        # The values fed to the balance alternate between 500000 and -499999.
        ("unitdrift", (500000, -999999, -42),
         (((1, 1, 0, 0), (0, -1, 0, 0), (1, 0, 1, 0)),),
         horizon, (500000, -999999, horizon // 2 - 42)),
        _mirror(horizon - 1),
        _cascade(horizon - 3),
        _phases(horizon - 1),
    )
