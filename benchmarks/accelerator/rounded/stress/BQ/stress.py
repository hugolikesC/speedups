"""Descending lines with one exception to an integral slope of minus one."""


def cases():
    # z = x+y = (x-1)//101 is -1 only at zero. The charge
    # 2 + 7z - 5z^2 + 3z^3 is -13 there and 2 at the other six points.
    start = (2, 7, 7, -5, -10, -5, 3, 9, 9, 3)

    # y = -x + (254-x)//997 stays at -x through the tie at 254.
    # At 255 the cost (x+2)*y^2 increases by 257*(256^2 - 255^2).
    drop = (0, 0, 0, 0, 0, 2, 0, 0, 1, 0)
    squares = 255 * 256 * 511 // 6
    cubes = (255 * 256 // 2)**2
    adjusted = cubes + 2 * squares + 257 * 511

    # x+y = (x+2)//m first reaches 1 at the final index t.
    # The two cubes cancel everywhere else, leaving t^3 - (t-1)^3.
    m = 10**15
    t = m - 2
    tie = (0, 0, 0, 0, 0, 0, -1000000, 0, 0, -1000000)
    delta = -1000000 * (3 * t * (t - 1) + 1)

    # x+y = (-x)//(m-1) is -1 even at the final exact division.
    # Only x=0 contributes to (x+y+1)*(x-y-5)^2, giving 25.
    origin = (25, 15, 35, -9, -2, 11, 1, -1, -1, 1)

    return (
        ("start", (7, -100, -1, 101, start), -1),
        ("drop", (256, -998, 254, 997, drop), adjusted),
        ("tie", (m-1, 1-m, 2, m, tie), delta),
        ("origin", (m, -m, 0, m-1, origin), 25),
    )
