"""Four reflected triangles. Depth t counts rows down from the last row.
Thus y=height-1-t, even when that row has a very large coordinate.
"""


def _powers(n):
    """Sums of the first through fourth powers of 1 through n."""
    a = n * (n + 1) // 2
    b = a * (2*n + 1) // 3
    return a, b, a*a, b * (6*a - 1) // 5


def _corner(h, side):
    # The first inequality gives x >= h-side. The second is exactly
    # x <= y on integers, even though its real line lies just below y=x.
    # For each k=1+y-x in 1..side there are side+1-k points.
    # The expanded cubic cancels down to k^3 at every such point.
    rules = ((-h, 0, -h*(h-side)), (h, -h, h-1))
    c = (1, -3, 3, 3, -6, 3, -1, 3, -3, 1)
    _, _, cubes, fourths = _powers(side)
    return ("Tiny triangle in the far corner", h, h, rules, c,
            (side+1)*cubes - fourths)


def _half_apex(h, m):
    # The apex lies halfway between columns. At depth t the integer
    # columns are t through 2m-1-t. For j=m-t in 1..m their sum is
    # (2m-1)*j, and the row number is h-m-1+j. Weight each point by x*y^2.
    rules = ((-1, -1, 1-h), (1, -1, 2*m-h))
    c = (0, 0, 0, 0, 0, 0, 0, 0, 1, 0)
    offset = h - m - 1
    a, b, cubes, _ = _powers(m)
    want = (2*m-1) * (offset*offset*a + 2*offset*b + cubes)
    return ("Apex between two columns", 2*m, h, rules, c, want)


def _diagonals(n, offset):
    # On i+j=k-1, k positive, there are k copies of (6*k+offset)^3.
    a, b, cubes, fourths = _powers(n)
    return 216*fourths + 108*offset*cubes + 18*offset*offset*b + offset**3*a


def _six_residues(h, m):
    # Reflect 2*x+3*t <= 6*m-1. Write x=3*i+s and t=2*j+r.
    # The offsets 2*s+3*r are 0,2,3,4,5,7. The first five allow
    # i+j < m, while 7 allows only i+j < m-1. For k=i+j+1 the
    # linear form 2*x-3*y is 6*k + (2*s+3*r) - 6 - 3*(h-1).
    rules = ((2, -3, 6*m-1 - 3*(h-1)),)
    c = (0, 0, 0, 0, 0, 0, 8, -36, 54, -27)
    base = -6 - 3*(h-1)
    want = sum(_diagonals(m, base+j) for j in (0, 2, 3, 4, 5))
    want += _diagonals(m-1, base+7)
    return ("Six residue classes by the top edge", 3*m, h, rules, c, want)


def _one_tie(h, pivot):
    # Intersect t <= x + (x-pivot)/d and t <= x - (x-pivot)/d.
    # The interior pivot is the only column reaching t=x. Everywhere
    # else 0 < |x-pivot|/d < 1 and the last allowed depth is x-1.
    d = h - 1
    rules = ((-d-1, -d, -d*d-pivot), (1-d, -d, -d*d+pivot))
    c = (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
    # For 0 <= t < x the sum of x^2*y is ((2h-1)*x^3-x^4)/2.
    _, _, cubes, fourths = _powers(h-1)
    want = ((2*h-1)*cubes - fourths) // 2 + pivot*pivot*(h-1-pivot)
    return ("One extra point at the crossing", h, h, rules, c, want)


def cases():
    return (_corner(10**15, 17),
            _half_apex(61, 17),
            _six_residues(10**15-1, 10**14+1),
            _one_tie(10**15, 10**15 // 3))
