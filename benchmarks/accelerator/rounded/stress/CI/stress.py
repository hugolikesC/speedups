"""Four signed totals whose rounded increments alternate every two steps."""


def _cubes(count, start, step):
    # Expand (start + step*k)**3 and sum the powers of k below count.
    linear = count * (count - 1) // 2
    squares = linear * (2 * count - 1) // 3
    return (count * start**3 + 3 * start**2 * step * linear
            + 3 * start * step**2 * squares + step**3 * linear**2)


def cases():
    # (5 + 3*x - 2*y)**3 alternates between 7 cubed and 6 cubed.
    ties = (17, 3, -1, 2, (125, 225, -150, 135, -180, 60, 27, -54, 36, -8))

    # Consecutive levels have y = -5*k-2 and -5*k-4. Each pair contributes
    # -3563 - 12716*k - 15673*k**2 - 6174*k**3 for k from 0 through 127.
    falling = (256, -5, -3, 2, (-11, 17, 19, 31, -29, -37, 41, -43, 47, 53))

    # Both positions in pair k round to -k-1. With z = 1+x+2*y the price
    # z**3 + 7*z is -8 on even positions and zero on odd ones.
    limit = 10**15
    pairs = limit // 2
    cancel = (limit - 1, -pairs, -1, limit, (8, 10, 20, 3, 12, 12, 1, 6, 12, 8))

    # Price is (2 + 3*x - 5*y)**3. Even and odd positions begin at
    # y = -pairs and -1 respectively. Advancing by two adds slope to y.
    slope = limit - 1
    wide = (limit, slope, -limit, 2, (8, 36, -60, 54, -180, 150, 27, -135, 225, -125))
    step = 6 - 5 * slope
    total = _cubes(pairs, 2 + 5*pairs, step) + _cubes(pairs, 10, step)
    return (
        ("ties", ties, 9 * 7**3 + 8 * 6**3),
        ("falling", falling, -418813480768),
        ("cancel", cancel, -8 * pairs),
        ("wide", wide, total),
    )
