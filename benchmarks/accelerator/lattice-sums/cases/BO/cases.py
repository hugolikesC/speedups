"""Alternating floor comparisons with small signed net cubic charges."""


def _cube(c, a, b):
    """Expand (c + a*x + b*y)**3."""
    return (c**3, 3*c*c*a, 3*c*c*b, 3*c*a*a, 6*c*a*b, 3*c*b*b,
            a**3, 3*a*a*b, 3*a*b*b, b**3)


def _signed(k):
    """Expand (1 - 2*(x-2*y)) * (250000*y**2 + k)."""
    return (k, -2*k, 4*k, 0, 0, 250000, 0, 0, -500000, 1000000)


def _rows(n):
    # Use a positive multiple of eight. The right line adds
    # 1 - x/(2*(n-1)) to x/2. Equality holds on each positive even x.
    # At 2j, 2j+1 the ordinary charges are (5j)^3+5 and its negative.
    # Only x=0 changes branch, replacing 5 by 1-5.
    first = (
        "First pair exception", n, (1, 0, 2), "==", (n//2-1, n-1, n-1),
        (5, 0, 0, 0, 0, 0, 1, 9, 27, 27),
        (-4, -3, -9, 3, 18, 27, -1, -9, -27, -27),
        (1-5) - 5,
    )

    # With a negative slope, t=3*x+2*y is zero on even positions and
    # one on odd ones. Only odd positions pass. The two cubes collapse
    # to (-26+25*t)^3=-1 and (1-25*t)^3=1 on their respective branches.
    # The unpaired final position is even.
    falling = (
        "Falling parity", n-1, (-3, 1, 2), ">", (-3, 0, 2),
        _cube(-26, 75, 50), _cube(1, -75, -50), 1,
    )

    # For n=4m, the right line adds (x+1-m)/n to x/2. It disagrees on
    # even x < m-1 and odd x >= 3m-1. Since m is even there are m/2
    # even disagreements and m/2+1 odd ones. Both branches share a
    # signed quadratic in y which cancels on pairs. Starting from the
    # all-equal charge with total zero, each disagreement changes the
    # constant by -7 times the parity sign. One extra odd gives +7.
    m = n // 4
    reversal = (
        "Lead reverses across a tie", n, (1, 0, 2), "!=", (n//2+1, 1-m, n),
        _signed(-4), _signed(3), 7,
    )

    # For r=x-4*y, the test holds at r=0,1. Each complete four-sample
    # block contributes -1,-8,1,8. Only three samples remain at the end.
    blocks = (
        "Two-sample strips", 39, (1, 0, 4), ">=", (1, 2, 4),
        _cube(-1, -1, 4), _cube(-1, 1, -4), -1-8+1,
    )
    return first, falling, reversal, blocks


def cases():
    return _rows(10**15)
