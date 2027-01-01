"""Exact cubic sums on the common refinement of active branch intervals.

A subtree gives a single polynomial unless a test actually splits its
domain. Split subtrees give ordered (exclusive end, polynomial) runs.
Each guard adds at most four cuts regardless of the length of the schedule.
No global list of roots is needed. Polynomial keys i + 4*j encode x^i*y^j
without carries under multiplication because the total degree is at most 3.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, gt, ge

_OP = {"+": add, "-": sub, "*": mul,
       "<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">": "<", ">=": "<="}
_SLOT = (0, 1, 3, 6, 2, 4, 7, None, 5, 8, None, None, 9)


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    if e[0] == "if":
        _, var, op, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _point(yes if _OP[op]((u*t+v)*t+w, 0) else no, x, y)
    return _OP[e[0]](_point(e[1], x, y), _point(e[2], x, y))


def _cuts(op, u, v, w):
    """Return truth at minus infinity and integer positions that toggle it."""
    if u < 0 or (not u and v < 0):
        u, v, w, op = -u, -v, -w, _FLIP[op]
    if not u:
        if not v:
            return _OP[op](w, 0), ()
        if op == "==" or op == "!=":
            t, r = divmod(-w, v)
            return op == "!=", () if r else (t, t+1)
        if op == "<" or op == ">=":
            return op == "<", (-(w // v),)
        return op == "<=", (1 + (-w) // v,)

    # For positive u, P(t) <= 0 iff (2*u*t+v)^2 <= v^2-4*u*w.
    # Use P+1 for P < 0 and its complement, as all values are integers.
    outside = op in (">", ">=", "!=")
    disc = v*v - 4*u*(w + (op == "<" or op == ">="))
    if disc < 0:
        return outside, ()
    s = isqrt(disc)
    den = u + u
    if op == "==" or op == "!=":
        if s*s != disc:
            return outside, ()
        t, rem = divmod(-v-s, den)
        cuts = () if rem else (t, t+1)
        if s:
            t, rem = divmod(s-v, den)
            if not rem:
                cuts += (t, t+1)
        return outside, cuts
    low, stop = -((v+s) // den), (s-v) // den + 1
    return outside, (low, stop) if low < stop else ()


def _combine(op, p, q):
    # Keep scalar constants as integers. Aligned runs can share operands.
    if type(p) is int and type(q) is int:
        return _OP[op](p, q)
    if op == "*":
        if type(p) is int:
            p, q = q, p
        if type(q) is int:
            if not q:
                return 0
            return p if q == 1 else {i: c*q for i, c in p.items()}
        out = {}
        for i, c in p.items():
            for j, f in q.items():
                out[i+j] = out.get(i+j, 0) + c*f
        return out
    out = {0: p} if type(p) is int else p.copy()
    if type(q) is int:
        out[0] = out.get(0, 0) + (q if op == "+" else -q)
    elif op == "+":
        for i, c in q.items():
            out[i] = out.get(i, 0) + c
    else:
        for i, c in q.items():
            out[i] = out.get(i, 0) - c
    return out


def _pieces(e, lo, hi, a, b, d):
    if type(e) is int:
        return e
    if type(e) is str:
        return {1: 1} if e == "x" else ({4: 1} if a else b // d)
    op = e[0]
    if op == "if":
        _, var, rel, u, v, w, left, right = e
        if var == "y":
            if not a:
                t = b // d
                take = _OP[rel]((u*t+v)*t+w, 0)
                return _pieces(left if take else right, lo, hi, a, b, d)
            # Use -y for decreasing schedules so cut order stays increasing.
            if a < 0:
                slope, bias, v = -a, d-1-b, -v
            else:
                slope, bias = a, b
        first, cuts = _cuts(rel, u, v, w)
        if not first:
            left, right = right, left
        runs = []
        for t in cuts:
            # First x whose (possibly reflected) rounded value reaches t.
            end = t if var == "x" else -((bias - d*t) // slope)
            if end >= hi:
                break
            if end > lo:
                if end == lo+1:
                    part = _point(left, lo, (a*lo+b) // d)
                else:
                    part = _pieces(left, lo, end, a, b, d)
                if type(part) is list:
                    runs.extend(part)
                else:
                    runs.append((end, part))
                lo = end
            # A skipped level can put two toggles at the very same x.
            left, right = right, left
        if hi == lo+1:
            tail = _point(left, lo, (a*lo+b) // d)
        else:
            tail = _pieces(left, lo, hi, a, b, d)
        if not runs:
            return tail
        if type(tail) is list:
            runs.extend(tail)
        else:
            runs.append((hi, tail))
        return runs

    p = _pieces(e[1], lo, hi, a, b, d)
    if op == "*" and not p:
        return 0
    q = _pieces(e[2], lo, hi, a, b, d)
    if type(p) is not list:
        if type(q) is not list:
            return _combine(op, p, q)
        return [(r, _combine(op, p, z)) for r, z in q]
    if type(q) is not list:
        return [(r, _combine(op, z, q)) for r, z in p]

    # Intersect ordered partitions in a single pass over their boundaries.
    i = j = 0
    runs = []
    while i < len(p):
        r, u = p[i]
        s, v = q[j]
        runs.append((r if r < s else s, _combine(op, u, v)))
        i += r <= s
        j += s <= r
    return runs


def _sum(lo, hi, p, a, b, d, total):
    if type(p) is int:
        return (hi-lo)*p
    if max(p) < 4:
        # Pure x terms. Centering on m/2 makes both odd central sums zero.
        h, m = hi-lo, lo+hi-1
        first = h*m // 2
        value = h*p.get(0, 0) + first*p.get(1, 0)
        if 2 in p:
            value += p[2]*h*(3*m*m + h*h - 1) // 12
        if 3 in p:
            value += p[3]*first*(m*m + h*h - 1) // 4
        return value
    c = [0]*10
    for key, value in p.items():
        c[_SLOT[key]] = value
    if lo:
        # Translate x to lo+x. This costs one floor sum per run, with a
        # length bounded by the run itself even for a very late change.
        b += a*lo
        if c[3] or c[6]:
            c[0] += lo*(c[1] + lo*(c[3] + lo*c[6]))
            c[1] += lo*(2*c[3] + 3*lo*c[6])
            c[3] += 3*lo*c[6]
        elif c[1]:
            c[0] += lo*c[1]
        if c[4] or c[7]:
            c[2] += lo*(c[4] + lo*c[7])
            c[4] += 2*lo*c[7]
        if c[8]:
            c[5] += lo*c[8]
    return total(hi-lo, a, b, d, tuple(c))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n*expr
    if type(expr) is str:
        if expr == "x":
            return n*(n-1) // 2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n <= 3:
        value = _point(expr, 0, b // d)
        if n >= 2:
            value += _point(expr, 1, (a+b) // d)
        if n == 3:
            value += _point(expr, 2, (2*a+b) // d)
        return value
    if -d < a < d and b // d == (a*(n-1)+b) // d:
        a = 0
    pieces = _pieces(expr, 0, n, a, b, d)
    if type(pieces) is not list:
        return _sum(0, n, pieces, a, b, d, total)
    runs = iter(pieces)
    hi, p = next(runs)
    lo = result = 0
    for end, q in runs:
        if p != q:
            result += _sum(lo, hi, p, a, b, d, total)
            lo, p = hi, q
        hi = end
    return result + _sum(lo, hi, p, a, b, d, total)
