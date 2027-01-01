"""Exact first-call comparison of two floor schedules with cubic charges."""
from operator import lt, le, gt, ge, eq, ne

RELATIONS = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}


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
