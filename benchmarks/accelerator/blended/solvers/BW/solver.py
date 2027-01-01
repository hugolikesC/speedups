"""Sum by storing polynomial differences on prefixes of the current interval.

A scalar stays a plain integer. A polynomial uses the callback's ten slots.
Only a branch that actually splits an interval needs a dictionary. Its entry
at k contributes on [lo, k), so adding a common cost changes just one entry.
A product of two such maps sweeps their endpoints from right to left.
"""

from math import isqrt

_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
_FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!="}


def _point(e, x, y):
    if type(e) is not tuple:
        return e if type(e) is int else x if e == "x" else y
    op = e[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        z = (u*t + v)*t + w
        take = rel in (("<", "<=", "!=") if z < 0 else
                       (">", ">=", "!=") if z > 0 else ("==", "<=", ">="))
        return _point(yes if take else no, x, y)
    p = _point(e[1], x, y)
    q = _point(e[2], x, y)
    return p + q if op == "+" else p - q if op == "-" else p*q


def _calc(op, p, q):
    if type(p) is int:
        if type(q) is int:
            return p + q if op == "+" else p - q if op == "-" else p*q
        if op == "-":
            p = (p, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        else:
            p, q = q, p
    if type(q) is int:
        if op != "*":
            return (p[0] + (q if op == "+" else -q),) + p[1:] if q else p
        if not q:
            return 0
        if q == 1:
            return p
        a, b, c, d, e, f, g, h, i, j = p
        return a*q, b*q, c*q, d*q, e*q, f*q, g*q, h*q, i*q, j*q
    a, b, c, d, e, f, g, h, i, j = p
    A, B, C, D, E, F, G, H, I, J = q
    if op == "+":
        return a+A, b+B, c+C, d+D, e+E, f+F, g+G, h+H, i+I, j+J
    if op == "-":
        if p == q:
            return 0
        return a-A, b-B, c-C, d-D, e-E, f-F, g-G, h-H, i-I, j-J
    # Both factors contain variables, so neither can have cubic terms.
    return (a*A, a*B+b*A, a*C+c*A, a*D+b*B+d*A, a*E+b*C+c*B+e*A,
            a*F+c*C+f*A, b*D+d*B, b*E+c*D+d*C+e*B, b*F+c*E+e*C+f*B, c*F+f*C)


def _merge(op, p, q, hi):
    # Each subtree owns its map. Keep large additive maps in place.
    if type(p) is not dict:
        if op == "-":
            p = {hi: p}
        else:
            p, q = q, p
    if type(q) is not dict:
        if op != "*":
            p[hi] = _calc(op, p[hi], q)
        elif q == 0:
            return 0
        elif q != 1:
            for k, v in p.items():
                p[k] = _calc("*", v, q)
        return p
    if op != "*":
        if op == "+" and len(p) < len(q):
            p, q = q, p
        for k, v in q.items():
            p[k] = _calc(op, p.get(k, 0), v)
        return p
    out = {}
    left = right = previous = 0
    for k in sorted(p.keys() | q.keys(), reverse=True):
        if k in p:
            left = _calc("+", left, p[k])
        if k in q:
            right = _calc("+", right, q[k])
        product = _calc("*", left, right)
        out[k] = _calc("-", product, previous)
        previous = product
    return out


def _build(e, lo, hi, a, b, d, y):
    if type(e) is not tuple:
        return e if type(e) is int else _X if e == "x" else y
    op = e[0]
    if op != "if":
        p, q = e[1], e[2]
        if type(p) is not int:
            p = _build(p, lo, hi, a, b, d, y)
        if op == "*" and p == 0:
            return 0
        if type(q) is not int:
            q = _build(q, lo, hi, a, b, d, y)
        if type(p) is not dict and type(q) is not dict:
            return _calc(op, p, q)
        return _merge(op, p, q, hi)

    _, var, rel, u, v, w, yes, no = e
    if yes == no:
        return _build(yes, lo, hi, a, b, d, y)
    # Use an increasing argument even for a descending staircase.
    if var == "y":
        if type(y) is int:
            w += (u*y + v)*y
            u = v = 0
        elif a < 0:
            v = -v
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    # Complement by exchanging children, leaving <= or ==. Strict
    # inequality on integers permits moving the constant by one.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1
    equal = rel in ("==", "!=")
    if not u:
        if not v:
            take = w == 0 if equal else w <= 0
            return _build(yes if take else no, lo, hi, a, b, d, y)
        root = (-w) // v
        if equal:
            if w % v:
                return _build(no, lo, hi, a, b, d, y)
            cuts = (root, root+1)
        else:
            cuts = (root+1,)
            no, yes = yes, no
    else:
        # (2*u*t + v)^2 <= discriminant. Equality needs integral roots.
        disc = v*v - 4*u*w
        if disc < 0:
            return _build(no, lo, hi, a, b, d, y)
        r = isqrt(disc)
        den = 2*u
        if equal:
            if r*r != disc:
                return _build(no, lo, hi, a, b, d, y)
            cuts = ()
            if (v+r) % den == 0:
                k = -(v+r) // den
                cuts = (k, k+1)
            if r and (r-v) % den == 0:
                k = (r-v) // den
                cuts += (k, k+1)
        else:
            left = -((v+r) // den)
            right = (r-v) // den + 1
            if left >= right:
                return _build(no, lo, hi, a, b, d, y)
            cuts = (left, right)

    # Map thresholds to their first x. For a < 0 use
    # -y = floor((-a*x+d-1-b)/d). Coincident cuts toggle twice.
    if var == "y":
        s, shift = (a, a-1-b) if a > 0 else (-a, b-d-a)
    edges = []
    for k in cuts:
        edge = k if var == "x" else (k*d + shift) // s
        if edge <= lo:
            no, yes = yes, no
        elif edge >= hi:
            break
        elif edges and edge == edges[-1]:
            edges.pop()
        else:
            edges.append(edge)
    if not edges:
        return no if type(no) is int else _build(no, lo, hi, a, b, d, y)
    out = {}
    if type(no) is int and type(yes) is int:
        for stop in edges:
            out[stop] = no - yes
            no, yes = yes, no
        out[hi] = no
        return out
    start = lo
    edges.append(hi)
    for stop in edges:
        if type(no) is int:
            part = no
        elif stop == start + 1:
            part = _point(no, start, (a*start+b)//d)
        else:
            part = _build(no, start, stop, a, b, d, y)
        # Extending local prefixes back to lo adds their sum before
        # start. Subtract that polynomial once at the shared boundary.
        if type(part) is dict:
            out.update(part)
            if start != lo:
                first = 0
                for value in part.values():
                    first = _calc("+", first, value)
                out[start] = _calc("-", out[start], first)
        else:
            out[stop] = part
            if start != lo:
                out[start] = _calc("-", out[start], part)
        start = stop
        no, yes = yes, no
    return out


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n*expr
    if n <= 2:
        first = _point(expr, 0, b//d)
        return first if n == 1 else first + _point(expr, 1, (a+b)//d)
    y = _Y
    if not (a % d):
        y = (b//d, a//d, 0, 0, 0, 0, 0, 0, 0, 0) if a else b//d
    terms = _build(expr, 0, n, a, b, d, y)
    if type(terms) is int:
        return n*terms
    if type(terms) is tuple:
        return total(n, a, b, d, terms)
    result = 0
    for stop, poly in terms.items():
        result += stop*poly if type(poly) is int else total(stop, a, b, d, poly)
    return result
