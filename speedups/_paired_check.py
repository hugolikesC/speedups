"""Check paired sums by clipping the gap between the lines to one unit."""
from math import comb

from ._rounded_check import oracle as _cubic

POWERS = tuple((k-j,j) for k in range(5) for j in range(k+1))


def choose(t, i):
    if t >= 0:
        return comb(t, i)
    return (-1)**i * comb(i-t-1, i)


def value(x, y, coeffs):
    return sum(c*x**i*y**j for c, (i,j) in zip(coeffs, POWERS) if c)


def grid(f):
    """Find binomial coefficients on i+j <= 4, with no rational arithmetic."""
    data = {(i,j): f(i,j) for i,j in POWERS}
    return {(i,j): sum((-1)**(i+j-r-s)*comb(i,r)*comb(j,s)*data[r,s]
                       for r in range(i+1) for s in range(j+1))
            for i,j in POWERS}


def _quartic(n, a, b, d, c, lower):
    """Integrate via the top edge and transpose the omitted lower strips.

    The argument of f is always (position, rounded quantity). No reflection
    is required, so the denominator follows ordinary Euclidean remainders.
    """
    def f(x, y):
        return value(x, y, c)
    result, sign = 0, 1
    while n:
        slope, a = divmod(a, d)
        shift, b = divmod(b, d)
        height = (a*(n-1)+b)//d
        table = grid(lambda x, z: f(x, slope*x + shift+z))
        result += sign*sum(w*comb(n, i+1)*comb(height, j) for (i,j), w in table.items() if w)
        if not height:
            break
        # The first height levels are missing before a moving prefix L.
        # A forward difference shifts j to j-1. Summing over x < L then
        # shifts i to i+1. The total degree bound stays at four.
        strips = [(j-1,i+1,w) for (i,j), w in table.items() if j and w]
        if not strips:
            break

        def f(x, y, coeffs=strips):
            return sum(w*choose(x,i)*choose(y,j) for i,j,w in coeffs)

        sign = -sign
        n, a, b, d = height, d, d-b+a-1, a
    return result


def primitive(c):
    """Return the coefficients of F(x,Y) with F(x,Y)-F(x,Y-1) = 12 P(x,Y)."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    # The primitive is zero at Y=0 and is polynomial at negative Y too.
    return (0, 0, 12*s+6*y+2*yy, 0, 12*x+6*xy+2*xyy, 6*y+6*yy+3*yyy,
            0, 12*xx+6*xxy, 6*xy+6*xyy, 4*yy+6*yyy, 0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)


def at_most(n, left, right, delta, cubic, fourth):
    """Sum delta(x,y) only where y <= z. Each line is (slope, intercept, divisor)."""
    a, b, d = left
    p, q, r = right
    # Let U=(a*x+b)/d and V=(p*x+q)/r. dr(V-U)=A*x+B.
    A, B, scale = p*d-a*r, q*d-b*r, d*r
    # V >= U accepts every point. V <= U-1 accepts none. In the strip
    # U-1 < V < U, floor(V) equals y or y-1. Thus the discrete primitive
    # difference between floor(V) and y-1 is either 12*delta(x,y) or zero.
    if A > 0:
        start = max(0, min(n, (-scale-B)//A+1))
        end = max(0, min(n, -(B//A)))
        lo, hi = end, n
    elif A < 0:
        start = max(0, min(n, B//(-A)+1))
        end = max(0, min(n, -((scale+B)//A)))
        lo, hi = 0, start
    elif B >= 0:
        return cubic(n, a, b, d, delta)
    elif B <= -scale:
        return 0
    else:
        start, end = 0, n
        lo = hi = 0
    result = 0
    if lo < hi:
        result = cubic(hi, a, b, d, delta)
        if lo:
            result -= cubic(lo, a, b, d, delta)
    if start < end:
        f = primitive(delta)

        def prefix(m):
            return fourth(m, p, q, r, f, cubic)-fourth(m, a, b-d, d, f, cubic)

        numerator = prefix(end)
        if start:
            numerator -= prefix(start)
        if numerator % 12:
            raise ArithmeticError("nonintegral strip contribution")
        result += numerator//12
    return result


def solve(n, left, relation, right, yes, no, cubic, fourth):
    """Total a cubic in x and floor(left), chosen by comparing both floor values."""
    if not n:
        return 0
    if relation in (">", ">=", "!="):
        yes, no = no, yes
    delta = tuple(y-z for y,z in zip(yes,no))
    result = cubic(n, *left, no) if any(no) else 0
    if not any(delta):
        return result
    p, q, r = right
    if relation in ("<", ">="):
        return result + at_most(n, left, (p, q-r, r), delta, cubic, fourth)
    result += at_most(n, left, right, delta, cubic, fourth)
    if relation in ("==", "!="):
        result -= at_most(n, left, (p, q-r, r), delta, cubic, fourth)
    return result


def oracle(n, left, relation, right, yes, no):
    return solve(n, left, relation, right, yes, no, _cubic, _quartic)
