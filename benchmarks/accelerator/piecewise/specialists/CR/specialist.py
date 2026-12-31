"""Sum the printing and frame charges for graduated exhibition stands."""

from math import isqrt


def solve(n, expr):
    if n == 0:
        return 0

    _, printing, fixed = expr
    _, area, rate = printing
    _, frame, setup = fixed
    initial = area[1][1] * area[2][1]
    wall = -rate[4]
    both, one = rate[5], rate[6]
    b, c, reinforced, standard = frame[3], frame[4], frame[5], frame[6]

    # The frame test is strict. An integer at the root still pays standard.
    last = n - 1
    if last * (last + b) + c <= 0:
        frames = n * standard
    else:
        count = (isqrt(b * b - 4 * c) - b) // 2 + 1
        frames = count * standard + (n - count) * reinforced

    # Both area prefixes are scaled by six to share one exact division.
    p = 6 * initial
    q = 3 * b - 1
    all_tiles = n * (p + last * (q + 2 * n))
    if wall == n:
        printed = one * all_tiles
    else:
        wall_tiles = wall * (p + (wall - 1) * (q + 2 * wall))
        printed = both * all_tiles - (both - one) * wall_tiles
    return setup[5] + frames + printed // 6
