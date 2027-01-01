"""Whole-unit adjustments on declining schedules with negative offsets."""


def cases():
    # At x=5 the numerator is exactly -21. The eight values of 2x+y+1
    # are 0, 2, 3, 5, 6, 8, 9, 10. Their cubes sum to 2617.
    tie = (8, -4, -1, 7, (1, 6, 3, 12, 12, 3, 8, 12, 6, 1))

    # The factor 3x+y+2 switches from zero to one at x=8.
    # Multiplying by (x-4)^2 leaves the squares of 4 through 8.
    switch = (13, -29, -18, 10, (32, 32, 16, -22, -8, 0, 3, 1, 0, 0))

    # All but the last row have y=-1. In the sum of (x-y)^3 replace
    # the final cube n^3 by (n+1)^3 because y falls to -2.
    n = 10**15
    tail = (n, -1, -1, n - 1, (0, 0, 0, 0, 0, 0, 1, -3, 3, -1))
    cubes = (n * (n + 1) // 2)**2 - n**3 + (n + 1)**3

    # Here x+y+1 equals floor((x-1)/d). Its first cube is -1.
    # Each subsequent complete block repeats one cube d times.
    m = 10**15 - 3
    d = 1000000007
    blocks = (m, 1 - d, -d - 1, d, (1, 3, 3, 3, 6, 3, 1, 3, 3, 1))
    k, rest = divmod(m - 1, d)
    grouped = -1 + d * (k * (k - 1) // 2)**2 + rest * k**3

    return (("tie", tie, 2617), ("switch", switch, 190),
            ("tail", tail, cubes), ("blocks", blocks, grouped))
