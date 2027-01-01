"""Which grid corner comes next along the stepped inner border of a round mosaic?"""


def initial(seed):
    radius = 10000 + seed % 9000001
    return radius, 0, radius


def step(radius, across, up):
    if (across + 1) * (across + 1) + up * up <= radius * radius:
        across += 1
    elif up > 0:
        up -= 1
    return radius, across, up


def control(state, ticks):
    from math import isqrt
    radius, across, up = state
    # On each diagonal the walk visits its rightmost interior lattice point.
    diagonal = min(radius, across - up + ticks)
    across = (diagonal + isqrt(2 * radius * radius - diagonal * diagonal)) // 2
    return radius, across, across - diagonal
