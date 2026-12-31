"""Sparse range dependencies separated by unrelated loop positions."""

from math import comb


def cases():
    x, y, z, w, t = (("var", i) for i in range(5))

    # Summing y-2 gives -3. A positive gap x-z summed for z<x and
    # x<n contributes C(n+1,3).
    n = 10**15 - 17
    bridge = ("bridge", ((n,), (3, 0), (0, 1, 0)),
              ("*", ("-", y, 2), ("-", x, z)), -3 * comb(n + 1, 3))

    # There are three choices of (y,z) and three choices of w.
    # Summing 120*C(t,5) over t<=x and x<n raises the lower index twice.
    n = 10**12 + 113
    falling = t
    for j in range(1, 5):
        falling = ("*", falling, ("-", t, j))
    remote = ("remote", ((n,), (2, 0), (1, 0, 1), (3, 0, 0, 0), (1, 1, 0, 0, 0)),
              falling, 9 * 120 * comb(n + 1, 7))

    # The two sets of positive gaps are independent. The sum of their
    # squares for a length m is m/2 times the sum of their first powers.
    # The lengths differ by two, so the difference of the ratios is -1.
    n = 10**12 + 39
    a, b = ("-", x, z), ("-", y, w)
    crossed = ("crossed", ((n,), (n + 2, 0), (0, 1, 0), (0, 0, 1, 0)),
               ("*", ("*", a, b), ("-", a, b)), -comb(n + 1, 3) * comb(n + 3, 3))

    # The first L odd numbers sum to L squared. The two stops are x
    # and x+8, each replicated by the free y and w positions six times.
    n = 10**15
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6
    split = ("split", ((n,), (2, 0), (2, 0, 0), (3, 0, 0, 0), (0, 1, 0, 8, 0)),
             ("+", ("*", 2, t), 1), 6 * (2 * second + 16 * first + 64 * n))

    # y is forced to zero, hence the inner stop is zero for every w.
    empty = ("hidden-empty", ((2,), (1, 0), (3, 0, 0), (10**14, 0, 0, 0), (0, 0, 8, 0, 0)),
             ("*", ("-", w, 1000000), ("+", x, 1)), 0)

    # Exchanging x and z preserves both inner bounds and reverses the sign.
    square = ("*", ("+", t, 1), ("+", t, 1))
    odd = ("*", ("*", ("-", x, z), square), ("*", ("-", y, 4), ("+", w, 1)))
    symmetry = ("mirror", ((4,), (3, 0), (4, 0, 0), (2, 0, 1, 0), (1, 3, 0, 3, 0)),
                odd, 0)

    # The last stop can exceed the maximum input constant. Differencing
    # consecutive fourth powers leaves one fourth power per (x,y,z) triple.
    n = 10**15
    square_next = ("*", ("+", w, 1), ("+", w, 1))
    square_now = ("*", w, w)
    difference = ("-", ("*", square_next, square_next), ("*", square_now, square_now))
    shifted = ("last-shift", ((3,), (2, 0), (1, 0, 1), (n, 8, 0, 0)),
               difference, 3 * (n**4 + (n + 8)**4 + (n + 16)**4))

    # x=0 has no y. At x=1, the z terms sum to -5. At x=2 they sum
    # to -5 and -6 for the two possible y. The w gaps sum to 1 and 3.
    stair = ("stair", ((3,), (0, 1), (2, 0, 1), (1, 1, 0, 0)),
             ("*", ("-", x, w), ("-", z, 3)), -5 + 3 * (-5 - 6))

    return bridge, remote, crossed, split, empty, symmetry, shifted, stair
