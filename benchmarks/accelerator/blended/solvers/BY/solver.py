"""Sum clipped polynomial runs by merging their changes at shared endpoints.

A subtree is one scalar, one dense cubic, or a list of (exclusive end,
value) pairs. Only branches which really split an active span build lists.
At a change from P to Q at t, add the prefix sum of P-Q up to t. Hence one
summation suffices per distinct boundary, even for products of two schedules.
When a single run interrupts a polynomial, we can correct just that run
in local coordinates. Each condition contributes at most four cuts.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne

# Scalar predicate, equality mode, invert result, shift for strict test.
_REL = {"==": (eq, True, False, 0), "!=": (ne, True, True, 0),
        "<=": (le, False, False, 0), ">": (gt, False, True, 0),
        "<": (lt, False, False, 1), ">=": (ge, False, True, 1)}
_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _one(t, x, y):
    if type(t) is int:
        return t
    if type(t) is str:
        return x if t == "x" else y
    op = t[0]
    if op == "if":
        _, var, rel, u, v, w, p, q = t
        z = x if var == "x" else y
        return _one(p if _REL[rel][0]((u*z+v)*z+w, 0) else q, x, y)
    p, q = t[1], t[2]
    if type(p) is tuple:
        p = _one(p, x, y)
    elif type(p) is str:
        p = x if p == "x" else y
    if type(q) is tuple:
        q = _one(q, x, y)
    elif type(q) is str:
        q = x if q == "x" else y
    return p*q if op == "*" else p+q if op == "+" else p-q


def _calc(op, p, q):
    if type(q) is int:
        if type(p) is int:
            return p*q if op == "*" else p+q if op == "+" else p-q
        if op == "-":
            return (p[0]-q,) + p[1:]
        p, q = q, p
    if type(p) is int:
        if op == "+":
            return (p+q[0],) + q[1:]
        a, b, c, d, e, f, g, h, i, j = q
        if op == "-":
            return p-a, -b, -c, -d, -e, -f, -g, -h, -i, -j
        if not p or p == 1:
            return q if p else 0
        return p*a, p*b, p*c, p*d, p*e, p*f, p*g, p*h, p*i, p*j

    a, b, c, d, e, f, g, h, i, j = p
    k, l, m, r, s, t, u, v, w, z = q
    if op == "+":
        return a+k, b+l, c+m, d+r, e+s, f+t, g+u, h+v, i+w, j+z
    if op == "-":
        return a-k, b-l, c-m, d-r, e-s, f-t, g-u, h-v, i-w, j-z
    # Both operands have positive formal degree. The bound of three
    # guarantees at least one is linear and the other at most quadratic.
    if d or e or f:
        a, b, c, k, l, m, r, s, t = k, l, m, a, b, c, d, e, f
    return (a*k, a*l+b*k, a*m+c*k, a*r+b*l, a*s+b*m+c*l, a*t+c*m,
            b*r, b*s+c*r, b*t+c*s, c*t)


def _runs(t, lo, hi, a, b, d):
    if type(t) is int:
        return t
    if type(t) is str:
        return _X if t == "x" else _Y if a else b
    op = t[0]
    if op != "if":
        p, q = t[1], t[2]
        if type(p) is tuple:
            p = _runs(p, lo, hi, a, b, d)
        elif type(p) is str:
            p = _X if p == "x" else _Y if a else b
        if op == "*" and p == 0:
            return 0
        if type(q) is tuple:
            q = _runs(q, lo, hi, a, b, d)
        elif type(q) is str:
            q = _X if q == "x" else _Y if a else b
        if type(p) is not list:
            if type(q) is not list:
                return _calc(op, p, q)
            return [(end, _calc(op, p, y)) for end, y in q]
        if type(q) is not list:
            return [(end, _calc(op, x, q)) for end, x in p]
        i = j = 0
        out = []
        while True:
            e, x = p[i]
            f, y = q[j]
            end = e if e < f else f
            out.append((end, _calc(op, x, y)))
            if end == hi:
                return out
            i += e <= f
            j += f <= e

    _, var, rel, u, v, w, yes, no = t
    compare, equal, invert, shift = _REL[rel]
    if not (u or v) or (var == "y" and not a):
        child = yes if compare((u*b+v)*b+w, 0) else no
        return _runs(child, lo, hi, a, b, d)
    # Reflect a decreasing y to -y, then every t threshold pulls back
    # to a single x threshold. Coincident cuts cancel skipped levels.
    if var == "y":
        if a < 0:
            slope, offset, v = -a, d-1-b, -v
        else:
            slope, offset = a, b

    # Normalize to equality or <= 0 with a positive leading coefficient.
    if u < 0 or (not u and v < 0):
        u, v, w = -u, -v, -w
        if not equal:
            invert, shift = not invert, 1-shift
    if invert:
        yes, no = no, yes
    w += shift

    if not u:
        last = -w // v
        if equal:
            if w % v:
                return _runs(no, lo, hi, a, b, d)
            cuts = (last, last+1)
        else:
            yes, no = no, yes
            cuts = (last+1,)
    else:
        # q(t) <= 0 iff |2*u*t + v| <= floor(sqrt(discriminant)).
        delta = v*v - 4*u*w
        if delta < 0:
            return _runs(no, lo, hi, a, b, d)
        s = isqrt(delta)
        den = 2*u
        left, right = -((v+s)//den), (s-v)//den
        if left > right or (equal and s*s != delta):
            return _runs(no, lo, hi, a, b, d)
        if equal:
            cuts = (left, left+1) if (s+v) % den == 0 else ()
            if s and (s-v) % den == 0:
                cuts += (right, right+1)
        else:
            cuts = (left, right+1)

    out = None
    for edge in cuts:
        if var == "y":
            edge = (edge*d-offset+slope-1)//slope
        if edge >= hi:
            break
        if edge > lo:
            piece = _runs(no, lo, edge, a, b, d)
            if out is None:
                out = piece if type(piece) is list else [(edge, piece)]
            elif type(piece) is list:
                out.extend(piece)
            else:
                out.append((edge, piece))
            lo = edge
        yes, no = no, yes
    tail = _runs(no, lo, hi, a, b, d)
    if out is None:
        return tail
    if type(tail) is list:
        out.extend(tail)
    else:
        out.append((hi, tail))
    return out


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if n <= 2:
        first = _one(expr, 0, b//d)
        return first if n == 1 else first + _one(expr, 1, (a+b)//d)
    if not a:
        # In a flat schedule b now holds the exact value of every y leaf.
        b, d = b//d, 1
    runs = _runs(expr, 0, n, a, b, d)
    if type(runs) is not list:
        return n*runs if type(runs) is int else total(n, a, b, d, runs)

    stop, base = runs[0]
    answer = 0
    for i in range(1, len(runs)):
        end, value = runs[i]
        if value != base:
            change = _calc("-", base, value)
            if type(change) is int:
                answer += stop * change
                base = value
            elif end == stop+1 or (end < n and runs[i+1][1] == base):
                # Keep base in force. Subtract its excess for exactly this
                # run in coordinates relative to the first (x,y) in it.
                k, l, m, r, s, t, u, v, w, z = change
                x = stop
                y, phase = divmod(a*x+b, d)
                c0 = k + x*(l+x*(r+x*u)) + y*(m+x*(s+x*v)+y*(t+x*w+y*z))
                width = end - stop
                if width == 1:
                    answer -= c0
                else:
                    c1 = l + x*(2*r+3*x*u) + y*(s+2*x*v+y*w)
                    c3 = r + 3*x*u + y*v
                    if 0 <= phase + a*(width-1) < d:
                        # The rounded variable stays fixed for the whole run.
                        tri = width*(width-1)//2
                        answer -= width*c0 + tri*(c1 + tri*u) + tri*(2*width-1)//3*c3
                    else:
                        c2 = m + x*(s+x*v) + y*(2*t+2*x*w+3*y*z)
                        c4 = s + 2*(x*v+y*w)
                        c5 = t + x*w + 3*y*z
                        local = (c0, c1, c2, c3, c4, c5, u, v, w, z)
                        answer -= total(width, a, phase, d, local)
            else:
                answer += total(stop, a, b, d, change)
                base = value
        stop = end
    return answer + (n*base if type(base) is int else total(n, a, b, d, base))
