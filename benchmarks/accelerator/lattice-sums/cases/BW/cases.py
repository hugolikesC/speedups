"""A fixed line against descending floors with long plateaus.

The answers use whole runs of equal values. The helpers sum the first,
second and third powers of the integers from one through t inclusive.
"""


def _linear(t):
    return t*(t+1)//2


def _square(t):
    return t*(t+1)*(2*t+1)//6


def _cube(t):
    return _linear(t)**2


def _mirror(m, width):
    # Each level from m-1 down to -m occupies width positions. Pair x
    # in the first half with n-1-x, whose level is -y-1. The fixed line
    # floors to -1, so the first member alone takes the strict branch.
    # Its (x+1)*y² and its partner's (n-x)*(-y)² add to (n+1)*y².
    # The first member also contributes a million times y³.
    n = 2*m*width
    return (
        "Mirror across minus one", n,
        (-1, m*width-1, width), ">", (0, -1, width+1),
        (0, 0, 0, 0, 0, 1, 0, 0, 1, 10**6),
        (1, 1, 2, 0, 2, 1, 0, 0, 1, 0),
        width*((n+1)*_square(m-1) + 10**6*_cube(m-1)),
    )


def _fixed_left(w):
    # The left floor is -3. The other one equals -3 exactly when
    # 2*(3w+1) < 3x <= 3*(3w+1), hence 2w+1 <= x <= 3w+1.
    # Start with x everywhere and replace it by -y*x² on that interval.
    n = 5*w+3
    lo, hi = 2*w, 3*w+1
    return (
        "Fixed row meets a long tie", n,
        (0, -2*w-1, w), "==", (-3, 0, 3*w+1),
        (0, 0, 0, 0, 0, 0, 0, -1, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
        _linear(n-1) + 3*(_square(hi)-_square(lo)) - (_linear(hi)-_linear(lo)),
    )


def _uneven(m, w):
    # In block j of 2w+1 positions, floor((-2x-1)/(2w+1)) is
    # -2j-1 for w+1 positions, then -2j-2 for w. The fixed floor
    # is -2m-1, so block m opens with a tie and begins the cubic cost.
    # Count each magnitude w+1 times, then remove one copy at every
    # even magnitude using (2t)^k = 2^k*t^k.
    block = 2*w+1
    before = (w+1)*_square(2*m) - 4*_square(m)
    after = (w+1)*(_cube(4*m)-_cube(2*m)) - 8*(_cube(2*m)-_cube(m))
    # The partial last block includes just one position of its even level.
    tail = (w+1)*(4*m+1)**3 + (4*m+2)**3
    return (
        "Alternating plateau lengths", 2*m*block+w+2,
        (-2, -1, block), "<=", (0, -2*m*block-1, block),
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
        (0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
        before - after - tail,
    )


def cases():
    # Seventeen copies each of 2, 1, 0, -1, -2 followed by six of -3.
    # At or above zero pay (y+1)². Below it pay -y.
    short = (
        "Short final step", 91,
        (-1, 50, 17), ">=", (0, 4, 9),
        (1, 0, 2, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, -1, 0, 0, 0, 0, 0, 0, 0),
        17*(9+4+1+1+2) + 6*3,
    )
    return (short, _mirror(500_000, 10**9), _fixed_left(10**13+27),
            _uneven(10**5+1, 10**8+11))
