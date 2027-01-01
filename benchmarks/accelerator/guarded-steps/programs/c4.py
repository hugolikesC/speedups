"""Which fixed-point coordinates does a plotter reach when it samples a planar cubic curve?"""


def initial(seed):
    x = seed % 1009
    y = seed // 7 % 2017
    dx = seed % 257 - 128
    dy = seed // 17 % 131 - 65
    return x, y, dx, dy, seed % 89 - 44, seed % 47 - 23, seed % 13 + 1, seed % 11 - 7


def step(x, y, dx, dy, ddx, ddy, jx, jy):
    x += dx
    y += dy
    dx += ddx
    dy += ddy
    ddx += jx
    ddy += jy
    return x, y, dx, dy, ddx, ddy, jx, jy


def control(state, ticks):
    x, y, dx, dy, ddx, ddy, jx, jy = state
    pairs = ticks * (ticks - 1) // 2
    triples = pairs * (ticks - 2) // 3
    return (
        x + ticks * dx + pairs * ddx + triples * jx,
        y + ticks * dy + pairs * ddy + triples * jy,
        dx + ticks * ddx + pairs * jx,
        dy + ticks * ddy + pairs * jy,
        ddx + ticks * jx,
        ddy + ticks * jy,
        jx,
        jy,
    )
