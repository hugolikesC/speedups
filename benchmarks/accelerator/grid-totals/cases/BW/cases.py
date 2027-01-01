"""Four grid boundaries where one row or column matters."""


def _roof(k):
    n, d = 2*k+1, k+1
    # At y=n the two walls demand x <= k-1 and x >= k+1.
    # At y=n-1 they allow exactly 0..2k, including both endpoints.
    # The roof peaks at y=n-1/d, just below the last grid row.
    rules = ((1, d, d*n+k-1), (-1, d, d*n-k-1))
    # The n by n square cancels (x-y)^3 by reflection across x=y.
    # The constant term leaves one unit for each surviving point.
    c = (1, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    return "Roof missing the top row", n, n+1, rules, c, n*n


def _tip(k):
    n = 2*k+1
    # |y-k| <= k*x. Every row is present for x=1..n. Exactly
    # (0,k) survives in the left column where the two walls meet.
    rules = ((-k, 1, k), (-k, -1, -k))
    # (x-1-y)^3 + 5xy. On the rectangle, exchange x-1 and y to
    # cancel every cubic. Then sum x and y independently. The tip
    # adds only (-1-k)^3 and would disappear with a strict inequality.
    c = (-1, 3, -3, -3, 11, -3, 1, -3, 3, -1)
    want = 5*(n*(n+1)//2)*(n*(n-1)//2) - (k+1)**3
    return "Left column reduced to its midpoint", n+1, n, rules, c, want


def _ledge(side):
    n = side-2
    # 1 <= x - side*(y-n) <= n. Moving one row shifts the entire
    # interval by the grid width, leaving just y=n, x=1..n. There is
    # one empty row above the ledge and a one-column gap at each end.
    rules = ((-1, side, side*n-1), (1, -side, n-side*n))
    # (2x-y-1)^2*(y+1) + 7. The doubled deviations 2x-(n+1)
    # run from 1-n to n-1 in steps of two. Their squares sum to
    # n*(n^2-1)/3 by the ordinary sums of x and x^2.
    c = (8, -4, 3, 4, -8, 3, 0, 4, -4, 1)
    want = (n+1)*(n*(n*n-1)//3) + 7*n
    return "Single row below the top edge", side, side, rules, c, want


def _ends(width, height):
    k = height//2
    # The left end includes y < k and the right end includes y > k.
    # Every interior column is complete. The parallel cuts therefore
    # leave width-1 points per row except at k, where both ends vanish.
    rules = ((-height, 1, k-1), (height, -1, height*(width-1)-k-1))
    # (y+1)^3 sums down a whole column to the triangular number squared.
    c = (1, 0, 3, 0, 0, 3, 0, 0, 0, 1)
    want = (width-1)*(height*(height+1)//2)**2 - (k+1)**3
    return "One row misses both end columns", width, height, rules, c, want


def cases():
    return (_roof(5*10**14-1),
            _tip(10**14+31),
            _ledge(10**15),
            _ends(10**15-7, 10**15))
