"""Exact cubic totals at concurrent grid boundaries.

The constructions use a square of side 4n. Taking n >= 5 also gives
small examples with the same intersections and integer point counts.
"""


def _fan(n):
    a, b = 3*n-1, 2*n-1
    # With t=x-a and s=y-b, the tight lines give -t <= s <= 2t.
    # All other lines meet them at (a,b) and are weaker for t >= 0.
    # No negative t works. At t=n the top hits the last grid row.
    normals = ((-3, -1), (1-4*n, 2*n-1), (-2, 1), (-5, 2),
               (-2*n-1, -2*n), (-4, 2), (-1, -1), (-3, 1))
    rules = tuple((u, v, u*a + v*b) for u, v in normals)
    cost = (0, 0, 0, 0, -1, 0, 0, 0, 1, 0)
    # Summing y(y-1) over y=b-t,...,b+2t gives
    # (3t+1)*(b*(b-1) + b*t + t²). Multiply by x=a+t.
    # The h values sum (a+t)*(3t+1) times 1, t, t² respectively.
    s1 = n*(n+1)//2
    s2 = n*(n+1)*(2*n+1)//6
    s3 = s1*s1
    s4 = n*(n+1)*(2*n+1)*(3*n*n+3*n-1)//30
    h0 = a*(n+1) + (3*a+1)*s1 + 3*s2
    h1 = a*s1 + (3*a+1)*s2 + 3*s3
    h2 = a*s2 + (3*a+1)*s3 + 3*s4
    want = b*(b-1)*h0 + b*h1 + h2
    return ("Fan touching the top row", 4*n, 4*n, rules, cost, want)


def _thin(n):
    d = 2*n
    a = b = d-1
    # Here t=a-x and s=y-b. The two tight inequalities require
    # d*abs(2s-t) <= t. The rest are weaker on that cone. Since
    # 0 <= t <= a < d, integrality forces t=2s even in the widest
    # column. Thus (x,y)=(a-2j,b+j) for j=0,...,n-1.
    normals = ((d, 2*d-2), (1-d, -2*d), (3, 4),
               (2-d, 2-2*d), (d+1, 2*d), (-1, -4))
    rules = tuple((u, v, u*a + v*b) for u, v in normals)
    cost = (0, 0, 0, 0, 0, 0, 1, 6, 12, 8)
    # The cubic (x+2y)^3 is constant along this lattice progression.
    want = n*(a+2*b)**3
    return ("Alternating empty columns", 4*n, 4*n, rules, cost, want)


def _near(n):
    a, k = 2*n, 4*n-9
    # Each upper edge passes through (a+1/2, a+3+1/2). Write
    # h=2*(x-a)-1 and delta=y-x-3. The bounds h+d*delta <= 0
    # with d=k±8 and intervening slopes combine with the lower
    # edge to give -slack <= h+k*delta <= -8*abs(delta).
    upper = tuple((2-d, d, 2*a+3*d+1) for d in (k+2, k-8, k-2, k+8))
    lower = (k-2, -k, -2*a-3*k-1)
    cost = (0, 0, 0, 0, 0, 0, 0, -1, 1, 0)

    # With zero slack the only real solution is the common crossing.
    # It cannot be integral because h must be odd.
    empty = ("Half integer crossing", 4*n, 4*n, upper + (lower,), cost, 0)

    # Relax the lower numerator by eight. Now delta=0 permits
    # h=-7,-5,-3,-1. The charge xy(y-x) sums to 12*(a²-1)
    # over x=a-3,...,a with y=x+3. For delta=1 or -1 we must have
    # h+k*delta=-8, giving (1,5) and (4n-8,4n-6) respectively.
    relaxed = (lower[0], lower[1], lower[2]+8)
    want = 12*(a*a-1) + 20 + 2*(4*n-8)*(4*n-6)
    six = ("Six points after a small shift", 4*n, 4*n,
           upper + (relaxed,), cost, want)
    return empty, six


def cases():
    n = 10**15 // 4
    return (_fan(n), _thin(n), *_near(n))
