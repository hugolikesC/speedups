"""Exact sums over large grids with edges nearly parallel to the axes."""


def _four_edges(n):
    a, b = n - 4, n - 1
    j, t = b // 2, b // 2 + 1
    k, s = a // 3, 2 * a // 3
    rules = (
        (-n, 1, j),
        (n, -1, n * a - t),
        (1, -n, k),
        (-1, n, n * b - s),
    )
    # The first two rules affect only x=0 and x=a, the last two only
    # y=0 and y=b. The interior is full. Assign corners to horizontal
    # edges. The weight (2x+1)(2y+1) sums by differences of squares.
    c = (1, 2, 2, 0, 4, 0, 0, 0, 0, 0)
    interior = (a * a - 1) * (b * b - 1)
    left = (j + 1) ** 2 - 1                  # y from 1 through j
    right = (2 * a + 1) * (b * b - t * t)    # y from t through b-1
    bottom = (k + 1) ** 2                    # x from 0 through k
    top = (2 * b + 1) * ((a + 1) ** 2 - s * s)  # x from s through a
    want = interior + left + right + bottom + top
    return "Four clipped edges", a + 1, b + 1, rules, c, want


def _corner(n):
    # The tighter vertical cut removes exactly the two largest base-n
    # addresses nx+y. The horizontal cut removes only the shared corner.
    # Parallel redundant rules put the tightest intercept in the middle.
    rules = (
        (n, 1, n * n),
        (n, 1, n * n - 3),
        (1, n, n * n - 2),
        (n, 1, n * n - 1),
    )
    # xy(x-y) cancels in pairs on the full square. Of the two missing
    # points only (n-1,n-2) has nonzero weight.
    scale = 10**6
    c = (0, 0, 0, 0, 0, 0, 0, scale, -scale, 0)
    want = -scale * (n - 1) * (n - 2)
    return "Two missing corner cells", n, n, rules, c, want


def _wedge(n):
    h, d = n - 1, n - 2
    rules = ((1, -d, h - d * h), (-1, d + 1, (d + 1) * h - h))
    # At depth z=h-y below the meeting point, the inequalities give
    # d*z <= h-x <= (d+1)*z. At z=0 only x=h works. At z=1, x=0,1
    # work. Greater depths would require h-x >= 2d > h.
    # Evaluate (1+x+2y)^3 directly at these three points.
    c = (1, 3, 6, 3, 12, 12, 1, 6, 12, 8)
    want = (1 + 3 * h) ** 3 + (2 * h - 1) ** 3 + (2 * h) ** 3
    return "Shallow wedge at the top edge", n, n, rules, c, want


def _strip(d):
    n = 3 * d + 1
    a = n - 4
    rules = ((d, -1, d * a), (-d, 1, d - 2 - d * a))
    # With x=a+k, the strip requires 0 <= y-kd <= d-2. Each of the
    # first three columns skips one row before the next column starts.
    # The grid truncates the fourth column to the single point (3d,3d).
    # The weight is (y+1-x)^4 - (y-x)^4, so each column telescopes.
    c = (1, -4, 4, 6, -12, 6, -4, 12, -12, 4)
    want = 1  # final point
    for k in range(3):
        x = a + k
        want += ((k + 1) * d - 1 - x) ** 4 - (k * d - x) ** 4
    return "Three gaps in a steep strip", n, n, rules, c, want


def cases():
    n = 10**15
    return _four_edges(n), _corner(n), _wedge(n), _strip((n - 1) // 3)
