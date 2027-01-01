"""Exact line constraints on integer grids, including very sparse alignments."""


def _blocks(m):
    # At each seam mark, a cube has side x + 2*y + 1 mm. The marks
    # (1+3t, 1+2t) for 0 <= t < m give volumes (4+7t)^3 in mm³.
    first = m*(m-1)//2
    second = first*(2*m-1)//3
    volume = 64*m + 336*first + 588*second + 343*first*first
    return (
        "Cubes along a seam",
        "sum((x + 2*y + 1)**3 for x in range(n) for y in range(h) if 3*y == 2*x + 1)",
        dict(n=3*m+1, h=2*m+1),
        volume,
    )


def _bundles(m):
    # Exhaust a stock of individual cards in packs of five and seven.
    # Use both sizes and count choices of a divider gap in each pack row.
    # For x=7t and y=5(m-t), the interior t have mean m/2 and
    # sum of t(m-t) equal to (m-1)m(m+1)/6.
    layouts = (m-1)*(1+6*m) + 35*(m-1)*m*(m+1)//6
    return (
        "Mixed card packs",
        "sum((x + 1)*(y + 1) for x in range(n) for y in range(h) "
        "if 5*x == stock - 7*y and 0 < x and y > 0)",
        dict(n=7*m+1, h=5*m+1, stock=35*m),
        layouts,
    )


def _diagonal(span):
    # A sample at index x contributes x+1 square layers of side y+1.
    # The line forces x = 5 modulo span. For span > 5 only (5,5) and
    # (span+5, span+4) fit, the second in the very last column.
    return (
        "Sparse layer samples",
        "sum((x + 1)*(y + 1)**2 for x in range(n) for y in range(h) "
        "if (span - 1)*x + 5 == span*y)",
        dict(n=span+6, h=span+6, span=span),
        216 + (span+6)*(span+5)**2,
    )


def _crossing(k):
    # Two almost parallel alignments select one pair of cube sizes.
    # Subtracting the equations gives y=x+1, so x=k-1. The signed
    # volume difference at that last grid corner is quadratic in k.
    return (
        "Nearly parallel guides",
        "sum(x**3 - y**3 for x in range(n) for y in range(h) "
        "if (k + 1)*x + 1 == k*y and k*x == (k - 1)*y)",
        dict(n=k, h=k+1, k=k),
        3*k*(1-k) - 1,
    )


def cases():
    return (
        _blocks((10**15-1)//3),
        _bundles(2*10**13),
        # Tick marks 14 and 21 units apart cannot coincide after a
        # one-unit shift. Their unshifted differences are multiples of 7.
        ("Offset tick marks",
         "sum(1 + x**2 + 3*y for x in range(n) for y in range(h) if 14*x + 1 == 21*y)",
         dict(n=121, h=83), 0),
        # The open and closed edges force 7x-11y = -3 on the lattice.
        # The nine marks (9+11t,6+7t) give signed offsets -3 through
        # -27 in steps of -3. Sum the cubes using the triangular number.
        ("Signed alignment error",
         "sum((x - 2*y)**3 for x in range(n) for y in range(h) "
         "if 7*x - 11*y > -4 and 11*y - 7*x >= 3)",
         dict(n=98, h=63), -27*45**2),
        _diagonal(10**15-6),
        _crossing(10**15-1),
    )
