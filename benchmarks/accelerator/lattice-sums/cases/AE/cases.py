"""Opposing rounded slopes with exact prices for their common plateau."""


def _squares(n):
    """Sum x² below n, excluding n."""
    return n * (n - 1) * (2*n - 1) // 6


def _cubes(n):
    """Sum x³ below n, excluding n."""
    return (n * (n - 1) // 2) ** 2


def _offset(d):
    # Five blocks of d days have left levels -3, -2, -1, 0, 1.
    # The right level is -1 on k < x <= k+r, strictly inside block
    # three. Monotonicity rules out any further ties.
    n = 5*d
    k = 9*d // 4
    r = d // 2 + 1
    lo, hi = k + 1, k + r + 1
    # Charge x²*y first. Starting from level 1, subtract x² once
    # for each block boundary still ahead. On the tie interval replace
    # -x² with (x+1)³, since the second rule charges (x-y)³.
    base = _squares(n) - sum(_squares(j*d) for j in range(1, 5))
    correction = _cubes(hi+1) - _cubes(lo+1) + _squares(hi) - _squares(lo)
    return ("Offset negative plateau", n, (1, -3*d, d), "!=", (-1, k, r),
            (0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 0, 0, 1, -3, 3, -1), base + correction)


def _mirror(t):
    # On block i of seven days, y=i-t and z=t-i. The middle block
    # belongs to the left rule, so x² has weight 1 up to cut, then -2.
    n = 7*(2*t + 1)
    cut = 7*(t + 1)
    # Pair x with n-1-x. Each nonzero magnitude j has seven pairs.
    # The mixed terms sum to (n-1)*j² per pair. The cubes give -2*j³.
    pairs = 7*((n-1)*_squares(t+1) - 2*_cubes(t+1))
    answer = pairs + 3*_squares(cut) - 2*_squares(n)
    return ("Seven days tied at zero", n, (1, -7*t, 7), "<=", (-1, cut-1, 7),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 1),
            (0, 0, 0, -2, 0, 0, 0, 0, 1, -1), answer)


def _ends(n):
    # At x=0 the levels are (1,-1). At x=n-1 they are (-1,1).
    # Between them both stay zero. Thus x³+y³ contributes the cubes
    # before the last day plus 1. Only the last day pays (x-y)³.
    return ("One day on either side", n, (-1, n-2, n-2), ">=", (1, -1, n-2),
            (0, 0, 0, 0, 0, 0, 1, 0, 0, 1),
            (0, 0, 0, 0, 0, 0, 1, -3, 3, -1), _cubes(n-1) + 1 + n**3)


def cases():
    # The left -2 plateau covers days 13..16, the right one 15..17.
    # At their overlap replace the odd-number cost 2x+1 with (x+2)³.
    small = ("Two shared days", 33, (2, -40, 7), "==", (-3, 31, 11),
             (0, 0, 0, 0, 0, 0, 1, -3, 3, -1),
             (1, 2, 0, 0, 0, 0, 0, 0, 0, 0),
             33**2 - 31 - 33 + 17**3 + 18**3)
    return small, _offset(2*10**14), _mirror(10**13 + 7), _ends(10**15 - 1)
