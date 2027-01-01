"""Delayed charges at exact step boundaries."""


def cases():
    # Only x=18 reaches 120. Its charge is x*x - 2*x + 5.
    last = (19, 6, 12, 120, (0, 0, 5, 0, -2, 0, 0, 1, 0, 0))

    # Every step is exact. y=4-4*x gives y^3-16*y=-64*x*(x-1)*(x-2).
    # The first three charges vanish. Sum the falling factorial of order three.
    m = 10**15
    falling = (8, -m, m, m // 4, (0, 0, -16, 0, 0, 0, 0, 0, 0, 1))
    negative = -64 * 8 * 7 * 6 * 5 // 4

    # At x=m-4 the numerator is exactly zero. Only the final three
    # positions have y=-1, giving the negatives of three consecutive squares.
    delayed = (m, -1, m - 4, m, (0, 0, 1, 0, 2, 0, 0, 1, 0, 0))
    tail = -(3 * (m - 1)**2 + 2)

    # On x=g*j+i the charge x*y*(y-1) first activates at x=2*g.
    # Each complete group has sum of indices g*g*j + g*(g-1)/2.
    # The final index starts a new group exactly at x=g*k.
    g, k = 10000000001, 99999
    groups = (g*k + 1, 7, 0, 7*g, (0, 0, 0, 0, -1, 0, 0, 0, 1, 0))
    s1 = k * (k - 1) // 2
    s2 = s1 * (2*k - 1) // 3
    full = g*g * (s1*s1 - s2) + g*(g - 1)//2 * (s2 - s1)

    return (
        ("last", last, 293),
        ("falling", falling, negative),
        ("delayed", delayed, tail),
        ("groups", groups, full + g*k*k*(k - 1)),
    )
