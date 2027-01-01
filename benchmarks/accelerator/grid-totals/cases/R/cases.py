"""Exact grid totals near corners where rounding can change feasibility."""


def _wedge(x0, y0, a):
    # Write i = x0-x and j = y0-y for distances from the corner.
    # With q = j-i these two rules say (a-1)q <= j <= a*q.
    # The normals have determinant one in absolute value.
    return ((-a, a-1, (a-1)*y0 - a*x0),
            (a-1, 2-a, (a-1)*x0 - (a-2)*y0))


def _build(m, k):
    # m is even and at least four. Here 0 <= j <= m-2, so the wedge
    # forces q = 0 and then j = i = 0. Removing the last column keeps
    # the wedge fixed but requires i >= 1, ruling out the only point.
    corner = _wedge(m-1, m-2, m)
    # Expand (a*x + b*y + d)^3. At the corner the base is -m-99.
    a, b, d = -64, 63, -37
    cube = (d**3, 3*a*d*d, 3*b*d*d, 3*a*a*d, 6*a*b*d, 3*b*b*d,
            a**3, 3*a*a*b, 3*a*b*b, b**3)
    single = ("One point at the upper right corner", m, m-1,
              corner, cube, (-m-99)**3)
    empty = ("The same corner one column outside", m-1, m-1,
             corner, cube, 0)

    # Spread the two rays just enough for many complete bands.
    # Each q in 0..k gives q+1 choices of j, with i = j-q in bounds.
    # At q = k+1 the least j is (k+1)^2, exactly one beyond the grid.
    # As q = x-y the weight 1+q^3 gives the triangular point count
    # plus the sums of q^3 and q^4 over 0..k.
    side = k*(k+2)+1
    bands = _wedge(side-1, side-1, k+2)
    count = (k+1)*(k+2)//2
    cubes = (k*(k+1)//2)**2
    fourths = k*(k+1)*(2*k+1)*(3*k*k+3*k-1)//30
    many = ("Last diagonal band ends at the grid edge", side, side,
            bands, (1, 0, 0, 0, 0, 0, 1, -3, 3, -1), count+cubes+fourths)

    # From the square's far corner the rule reads b*(i+j)+i <= b*h.
    # Every i+j < h fits since i <= h-1 = b. At i+j = h only i = 0
    # remains, and no larger sum fits. The whole triangle cancels by
    # swapping x and y in (x-y)*(x+y)^2. The extra point has x-y = h.
    h = m//2
    b = h-1
    cut = ((-h, -b, b*h - (h+b)*(m-1)),)
    tip = ("One extra point beyond a symmetric triangle", m, m,
           cut, (0, 0, 0, 0, 0, 0, 1, 1, -1, -1), h*(2*(m-1)-h)**2)
    return single, empty, many, tip


def cases():
    return _build(10**15, 30_000_000)
