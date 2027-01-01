"""Compare two floor lines with cubic charges.

A nonparallel pair has at most four regions. In a region of uncertain
rounding the two floors differ by zero or by a known sign. One discrete
primitive per line includes both the default charge and the change.
Nearby parallel phases instead telescope to one cubic and a few end
values. For distant shifts over complete periods the boundary correction
is itself cubic. There is no expansion by the period or by the length.
"""

from math import gcd
from operator import lt, le, eq, ne, ge, gt

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_SIDE = {"<": 1, ">=": 1, ">": -1, "<=": -1, "==": 0, "!=": 0}
_ZERO = (0,)*10


def _short(lo, hi, left, test, right, yes, no):
    a, b, d = left
    p, q, r = right
    result = 0
    for x in range(lo, hi):
        y = (a*x+b)//d
        c = yes if test(y, (p*x+q)//r) else no
        A, B, C, D, E, F, G, H, I, J = c
        result += A + x*(B+x*(D+x*G)) + y*(C+x*(E+x*H)+y*(F+x*I+y*J))
    return result


def _change(c, x, step=1):
    """Substitute x + step*i for the original horizontal coordinate."""
    if c == _ZERO:
        return c
    A, B, C, D, E, F, G, H, I, J = c
    ss = step*step
    return (A+x*(B+x*(D+x*G)), step*(B+x*(2*D+3*x*G)), C+x*(E+x*H),
            ss*(D+3*x*G), step*(E+2*x*H), F+x*I, ss*step*G, ss*H, step*I, J)


def _difference(f, h, j):
    # F(x+h,y+j) - F(x,y) is cubic. Expand first in x, then in y.
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = f
    u = A+h*(B+h*(C+h*D))
    v = B+h*(2*C+3*h*D)
    w = C+3*h*D
    m = E+h*(F+h*G)
    k = F+2*h*G
    t = H+h*I
    return (j*(u+j*(m+j*(t+j*J))), j*(v+j*(k+j*I)),
            u-A+j*(2*m+j*(3*t+4*j*J)), j*(w+j*G), v-B+j*(2*k+3*j*I),
            m-E+j*(3*t+6*j*J), j*D, 3*h*D+2*j*G, 2*h*G+3*j*I, h*I+4*j*J)


def _slide(n, a, b, d, q, base, f, h, cubic):
    # z(x+h) = y(x)+j. Restore the ends of the shifted z sum by
    # subtracting F(x+n,z(x+n))-F(x,z(x)) for x in [0,h).
    # Negative shifts reverse the sign and use the interval [h,0).
    j = (a*h+q-b)//d
    c = tuple(12*x+y for x, y in zip(base, _difference(f, h, j)))
    if h > 4:
        # Here d divides n, so z(x+n) = z(x)+a*(n//d).
        correction = -cubic(h, a, q, d, _difference(f, n, a*(n//d)))
    else:
        _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = f
        def edge(x):
            z = (a*x+q)//d
            return z*(A+x*(B+x*(C+x*D))+z*(E+x*(F+x*G)+z*(H+x*I+z*J)))
        if h == 1:
            correction = edge(0)-edge(n)
        elif h == -1:
            correction = edge(n-1)-edge(-1)
        elif h > 0:
            correction = sum(edge(i)-edge(n+i) for i in range(h))
        else:
            correction = sum(edge(n+i)-edge(i) for i in range(h, 0))
    return (cubic(n, a, b, d, c) + correction)//12


def _strip(n, a, b, d, p, q, r, base, other, s, cubic, fourth):
    # Here z = y or y+s. F(x,y+s)-F(x,y) is 12*(other-base)(x,y)
    # for either sign, including at negative y. Combine -F with base.
    A, B, C, D, E, G, H, I, J, K = (u-v for u, v in zip(other, base))
    f = (0, 0, s*(12*A+2*G)-6*C, 0, s*(12*B+2*J)-6*E,
         s*(6*C+3*K)-6*G, 0, 12*s*D-6*I, 6*(s*E-J), 4*s*G-6*K,
         0, 12*s*H, 6*s*I, 4*s*J, 3*s*K)
    if a == p and d == r:
        if (a+q-b) % d == 0:
            h = 1
        elif (q-b-a) % d == 0:
            h = -1
        else:
            h = ((b-q)*pow(a, -1, d)) % d
            if d-h <= 4:
                h -= d
        if h <= 4:
            return _slide(n, a, b, d, q, base, f, h, cubic)
        tail = n % d
        if tail <= 4:
            m = n-tail
            result = _slide(m, a, b, d, q, base, f, h, cubic)
            if tail:
                result += _short(m, n, (a, b, d), ne, (a, q, d), other, base)
            return result
    g = tuple(12*x-y for x, y in zip(base, f))
    if not (H or I or J or K):
        return (cubic(n, a, b, d, g) + cubic(n, p, q, r, f[:10]))//12
    g += (-f[10], -f[11], -f[12], -f[13], -f[14])
    return (fourth(n, a, b, d, g, cubic) + fourth(n, p, q, r, f, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return cubic(n, *left, yes)
    if n <= 4:
        return _short(0, n, left, _TEST[rel], right, yes, no)
    a, b, d = left
    p, q, r = right
    # Base applies on a tie. Side indicates which sign of z-y changes
    # the charge, with 0 selecting either nonzero sign.
    side = _SIDE[rel]
    base, other = (yes, no) if rel in ("==", ">=", "<=") else (no, yes)
    if d == r:
        slope, offset, unit = p-a, q-b, d
    else:
        slope, offset, unit = p*d-a*r, q*d-b*r, d*r

    if not slope:
        if not offset or offset*side < 0:
            return cubic(n, a, b, d, base)
        if abs(offset) >= unit:
            return cubic(n, a, b, d, other)
        # Divide both equal slopes to their common lowest denominator.
        # Flooring the intercept in these units preserves each floor.
        common = gcd(a, d)
        a, b, d = a//common, b//common, d//common
        q //= r//d
        gap = q-b
        if not gap or abs(gap) == d:
            return cubic(n, a, b, d, other if gap else base)
        width = abs(gap)
        if n % d == 0 and base[1:] == other[1:]:
            return cubic(n, a, b, d, base) + (n//d)*width*(other[0]-base[0])
        if width <= 2 or d-width <= 2:
            # At most two residues select the rarer rate. Each is an
            # arithmetic progression in both x and y.
            if width*2 > d:
                base, other = other, base
                gap += -d if gap > 0 else d
            inv = pow(a, -1, d)
            x = ((-max(0, gap)-b)*inv) % d
            result = cubic(n, a, b, d, base) if base != _ZERO else 0
            change = tuple(u-v for u, v in zip(other, base))
            for _ in range(abs(gap)):
                if x < n:
                    result += cubic((n-1-x)//d+1, a, (a*x+b)//d, 1, _change(change, x, d))
                x = (x+inv) % d
            return result
        return _strip(n, a, b, d, a, q, d, base, other, 1 if gap > 0 else -1, cubic, fourth)

    # A pair already a unit apart and drifting farther cannot switch.
    if (slope > 0 and offset >= unit) or (slope < 0 and offset <= -unit):
        c = other if slope*side >= 0 else base
        return cubic(n, a, b, d, c) if c != _ZERO else 0

    # When one floor is affine, z-y itself is a single floor. Otherwise
    # work with the unrounded difference. Orient it to increase in x.
    exact = True
    if a % d == 0:
        offset += (b % d)*(unit//d)
    elif p % r == 0:
        offset += unit-1-(q % r)*(unit//r)
    else:
        exact = False
    sign = 1
    if slope < 0:
        slope, side, sign = -slope, -side, -1
        offset = unit-1-offset if exact else -offset
    mid = -(offset//slope)
    high = -((offset-unit)//slope)
    # Region tags 0 and 2 mean base and other. +/-1 denote strips.
    if exact:
        parts = ((mid if side <= 0 else 0, 2), (high if side >= 0 else n, 0), (n, 2))
    else:
        low = (-unit-offset)//slope + 1
        parts = ((low if side <= 0 else 0, 2), (mid, -sign if side <= 0 else 0),
                 (high if side >= 0 else n, sign if side >= 0 else 0), (n, 2))

    lo = result = 0
    for end, tag in parts:
        if end <= lo:
            continue
        hi = n if end > n else end
        length = hi-lo
        if tag in (0, 2):
            c = base if not tag else other
            if c != _ZERO:
                result += cubic(length, a, b+a*lo, d, _change(c, lo) if lo else c)
        elif length <= 4:
            result += _short(lo, hi, left, _TEST[rel], right, yes, no)
        else:
            u, v = (_change(base, lo), _change(other, lo)) if lo else (base, other)
            result += _strip(length, a, b+a*lo, d, p, q+p*lo, r, u, v, tag, cubic, fourth)
        if hi == n:
            return result
        lo = hi
