"""Intersect active polynomial intervals, then sum the changes at their ends.

An expression with no internal switch returns a scalar or a coefficient
tuple. Only a real change of branch needs a list of (exclusive end, value)
pairs. Products merge two such lists in one pass. At a shared endpoint
the two neighboring integrals need just one prefix of their difference.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne


_TEST = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}
_REVERSE = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _one(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    op = e[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _one(yes if _TEST[rel]((u*t+v)*t+w, 0) else no, x, y)
    left, right = _one(e[1], x, y), _one(e[2], x, y)
    return left + right if op == "+" else left - right if op == "-" else left * right


def _poly(op, p, q):
    if type(p) is int:
        if type(q) is int:
            return p + q if op == "+" else p - q if op == "-" else p * q
        if op == "-":
            a, b, c, d, e, f, g, h, i, j = q
            return p-a, -b, -c, -d, -e, -f, -g, -h, -i, -j
        p, q = q, p
    if type(q) is int:
        if op == "*":
            if q == 1:
                return p
            if not q:
                return 0
            a, b, c, d, e, f, g, h, i, j = p
            return a*q, b*q, c*q, d*q, e*q, f*q, g*q, h*q, i*q, j*q
        if not q:
            return p
        return (p[0]+q if op == "+" else p[0]-q,) + p[1:]

    A, B, C, D, E, F, G, H, I, J = p
    a, b, c, d, e, f, g, h, i, j = q
    if op == "+":
        return A+a, B+b, C+c, D+d, E+e, F+f, G+g, H+h, I+i, J+j
    if op == "-":
        return A-a, B-b, C-c, D-d, E-e, F-f, G-g, H-h, I-i, J-j
    # Both tuples came from subtrees of syntactic degree >= 1. The sum
    # of the degrees is at most three, so neither has any cubic terms.
    return (A*a, A*b+B*a, A*c+C*a, A*d+B*b+D*a, A*e+B*c+C*b+E*a,
            A*f+C*c+F*a, B*d+D*b, B*e+C*d+D*c+E*b, B*f+C*e+E*c+F*b, C*f+F*c)


def _intersect(op, p, q):
    """At least one argument changes along the current interval."""
    if type(q) is int and not q:
        return 0 if op == "*" else p
    if type(p) is not list:
        return [(end, _poly(op, p, f)) for end, f in q]
    if type(q) is not list:
        return [(end, _poly(op, f, q)) for end, f in p]

    i = j = 0
    result = []
    while i < len(p):
        left, f = p[i]
        right, g = q[j]
        result.append((left if left < right else right, _poly(op, f, g)))
        i += left <= right
        j += right <= left
    return result


def _regions(rel, u, v, w, yes, no):
    """Return the initial arm, alternate arm and sorted integer toggle points."""
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _REVERSE[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1  # An integer is negative exactly when adding one makes it <= 0.
    equality = rel in ("==", "!=")
    if not u:
        if not equality:
            return yes, no, ((-w)//v + 1,)
        k, remainder = divmod(-w, v)
        return no, yes, (() if remainder else (k, k+1))

    # For positive u, P(t) <= 0 iff (2*u*t + v)**2 <= discriminant.
    disc = v*v - 4*u*w
    if disc < 0:
        return no, yes, ()
    radius = isqrt(disc)
    den = u + u
    if not equality:
        return no, yes, (-((v+radius)//den), (radius-v)//den+1)
    if radius*radius != disc:
        return no, yes, ()
    cuts = ()
    if (v+radius) % den == 0:
        k = -(v+radius)//den
        cuts = (k, k+1)
    if radius and (radius-v) % den == 0:
        k = (radius-v)//den
        cuts += (k, k+1)
    return no, yes, cuts


def _build(e, lo, hi, plan):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else plan[3]
    op = e[0]
    if op != "if":
        left = _build(e[1], lo, hi, plan)
        if op == "*" and left == 0:
            return 0
        right = _build(e[2], lo, hi, plan)
        if type(left) is list or type(right) is list:
            return _intersect(op, left, right)
        return _poly(op, left, right)

    _, var, rel, u, v, w, yes, no = e
    a, shift, d, y = plan
    if var == "y":
        if not a:
            active = yes if _TEST[rel]((u*y+v)*y+w, 0) else no
            return _build(active, lo, hi, plan)
        if a < 0:
            v = -v  # Test -y instead, an increasing floor schedule.
    if not u and not v:
        return _build(yes if _TEST[rel](w, 0) else no, lo, hi, plan)
    arm, other, cuts = _regions(rel, u, v, w, yes, no)
    spans = []
    for end in cuts:
        if var == "y":
            end = (end*d + shift) // abs(a)
        if end >= hi:
            break
        if end > lo:
            part = _build(arm, lo, end, plan)
            if type(part) is list:
                spans.extend(part)
            else:
                spans.append((end, part))
            lo = end
        # Equal cuts are possible when a floor step skips a whole region.
        arm, other = other, arm
    part = _build(arm, lo, hi, plan)
    if not spans:
        return part
    if type(part) is list:
        spans.extend(part)
    else:
        spans.append((hi, part))
    return spans


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n <= 2:
        first = _one(expr, 0, b//d)
        return first if n == 1 else first + _one(expr, 1, (a+b)//d)
    # For negative a, -y = floor((-a*x + d-1-b)/d). In either direction
    # the first x reaching level t in the increasing schedule is
    # (t*d + shift)//abs(a). Collapse a constant schedule up front.
    start = b//d
    rise = (a*(n-1)+b)//d - start
    if not rise:
        plan = (0, 0, d, start)
    else:
        shift = a-1-b if a > 0 else b-a-d
        # If both endpoints fit an integer line, the difference between
        # the unrounded input and that line is in [0,1) at both ends.
        # It is affine, so the same holds throughout. Eliminate y.
        y = _Y
        if rise % (n-1) == 0:
            y = (start, rise//(n-1), 0, 0, 0, 0, 0, 0, 0, 0)
        plan = (a, shift, d, y)
    pieces = _build(expr, 0, n, plan)
    if type(pieces) is not list:
        return pieces*n if type(pieces) is int else total(n, a, b, d, pieces)

    result = 0
    after = 0
    # The unprocessed prefix has been charged at polynomial 'after'.
    # Correct one-point regions locally without changing that baseline.
    for i in range(len(pieces)-1, -1, -1):
        end, value = pieces[i]
        if value == after:
            continue
        delta = _poly("-", value, after)
        if type(delta) is int:
            result += end * delta
        elif i and pieces[i-1][0] == end-1:
            x = end - 1
            y = (a*x+b)//d
            c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = delta
            result += (c0 + x*(c1+x*(c3+x*c6))
                       + y*(c2+x*(c4+x*c7)+y*(c5+x*c8+y*c9)))
            continue
        else:
            result += total(end, a, b, d, delta)
        after = value
    return result
