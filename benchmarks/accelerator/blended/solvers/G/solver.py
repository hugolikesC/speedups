"""Sum active polynomial pieces using the change in price at each boundary.

Only visit a branch on its own intervals. Arithmetic merges two sorted lists
of endpoints, so one operand never forces another to be parsed again.
Each piece uses either three affine coefficients or all ten cubic slots.
Each branch has at most four edges in x, even for decreasing staircases.
The number of pieces is therefore bounded by the size of the expression.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, ge, gt


_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_OTHER = {">": "<=", ">=": "<", "!=": "=="}
_OP = {"+": add, "-": sub, "*": mul}
_PAD = (0,) * 7


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    if e[0] == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    return _OP[e[0]](_point(e[1], x, y), _point(e[2], x, y))


def _poly(op, p, q):
    if op != "*":
        if len(p) == len(q) == 3:
            if op == "+":
                return p[0]+q[0], p[1]+q[1], p[2]+q[2]
            return p[0]-q[0], p[1]-q[1], p[2]-q[2]
        if len(p) == 3:
            p += _PAD
        if len(q) == 3:
            q += _PAD
        return tuple(map(_OP[op], p, q))

    # The degree limit guarantees at least one affine factor.
    if len(p) != 3:
        p, q = q, p
    a, b, c = p
    if len(q) == 3:
        r, s, t = q
        if not (b or c):
            return a*r, a*s, a*t
        if not (s or t):
            return a*r, b*r, c*r
        return a*r, a*s+b*r, a*t+c*r, b*s, b*t+c*s, c*t, 0, 0, 0, 0
    r, s, t, f, g, h, i, j, k, l = q
    return (a*r, a*s+b*r, a*t+c*r, a*f+b*s, a*g+b*t+c*s, a*h+c*t,
            a*i+b*f, a*j+b*g+c*f, a*k+b*h+c*g, a*l+c*h)


def _combine(op, p, q, hi):
    if type(p) is tuple:
        return [(end, _poly(op, p, right)) for end, right in q]
    if type(q) is tuple:
        return [(end, _poly(op, left, q)) for end, left in p]
    pieces = []
    i = j = 0
    while True:
        x, left = p[i]
        y, right = q[j]
        end = x if x < y else y
        pieces.append((end, _poly(op, left, right)))
        if end == hi:
            return pieces
        if end == x:
            i += 1
        if end == y:
            j += 1


def _edges(u, v, w, equality):
    """Integer edges of equality or a convex nonpositive interval."""
    if not u:
        t, r = divmod(-w, v)
        return () if r else (t, t+1)
    disc = v*v - 4*u*w
    if disc < 0:
        return ()
    root = isqrt(disc)
    den = 2*u
    if not equality:
        # (2*u*t + v)**2 <= disc, with an inclusive upper root.
        return -((root+v)//den), (root-v)//den + 1
    if root*root != disc:
        return ()
    t, r = divmod(-v-root, den)
    edges = () if r else (t, t+1)
    if root:
        t, r = divmod(-v+root, den)
        if not r:
            edges += (t, t+1)
    return edges


def _pieces(e, lo, hi, ctx):
    if type(e) is int:
        return e, 0, 0
    if type(e) is str:
        return (0, 1, 0) if e == "x" else ctx[3]
    if e[0] != "if":
        left = _pieces(e[1], lo, hi, ctx)
        if e[0] == "*" and left == (0, 0, 0):
            return left
        right = _pieces(e[2], lo, hi, ctx)
        if type(left) is tuple and type(right) is tuple:
            return _poly(e[0], left, right)
        return _combine(e[0], left, right, hi)

    _, var, rel, u, v, w, yes, no = e
    a, b, d, y = ctx
    if hi == lo + 1:
        return _point(e, lo, (a*lo+b)//d), 0, 0
    if not (u or v) or (var == "y" and not a):
        t = y[0]
        return _pieces(yes if _TEST[rel]((u*t+v)*t+w, 0) else no, lo, hi, ctx)
    if (u or v) < 0:
        u, v, w = -u, -v, -w
        rel = _FLIP[rel]
    if rel in _OTHER:
        rel = _OTHER[rel]
        yes, no = no, yes
    if rel == "<":
        w += 1

    if not u and rel != "==":
        # Below t the true arm runs. Map the first excluded level to x.
        t = (-w)//v + 1
        if var == "y":
            if a > 0:
                t = -((b - t*d)//a)
            else:
                t = (t*d - b)//a + 1
                yes, no = no, yes
        if t <= lo:
            return _pieces(no, lo, hi, ctx)
        if t >= hi:
            return _pieces(yes, lo, hi, ctx)
        cuts = (t,)
        first, second = yes, no
    else:
        cuts = _edges(u, v, w, rel == "==")
        if not cuts:
            return _pieces(no, lo, hi, ctx)
        if var == "y":
            if a > 0:
                cuts = tuple(-((b-t*d)//a) for t in cuts)
            else:
                cuts = tuple((t*d-b)//a + 1 for t in reversed(cuts))
        if cuts[-1] <= lo or cuts[0] >= hi or cuts[0] == cuts[-1]:
            return _pieces(no, lo, hi, ctx)
        first, second = no, yes

    # Retain duplicate cuts. Skipped levels and adjacent integer roots
    # can toggle twice at one x, producing no intervening interval.
    out = []
    for end in cuts:
        if end >= hi:
            break
        if end > lo:
            part = _pieces(first, lo, end, ctx)
            if type(part) is tuple:
                out.append((end, part))
            else:
                out.extend(part)
            lo = end
        first, second = second, first
    last = _pieces(first, lo, hi, ctx)
    if not out:
        return last
    if type(last) is tuple:
        out.append((hi, last))
    else:
        out.extend(last)
    return out


def _prefix(n, a, b, d, p, total):
    if len(p) == 3:
        if not p[2]:
            if not p[1]:
                return n * p[0]
            return n * (2*p[0] + (n-1)*p[1]) // 2
        p += _PAD
    return total(n, a, b, d, p)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n == 1:
        return _point(expr, 0, b//d)
    if n == 2:
        return _point(expr, 0, b//d) + _point(expr, 1, (a+b)//d)
    # Each step of y is floor(a/d) or one more. An integer average
    # step forces every step to agree. A nonintegral slope must use
    # both steps after d increments, so only check shorter schedules.
    if n <= d:
        start = b // d
        step, rem = divmod((a*(n-1)+b)//d - start, n-1)
        if not rem:
            a, b, d = step, start, 1
    y = (0, 0, 1) if a % d else (b//d, a//d, 0)
    pieces = _pieces(expr, 0, n, (a, b, d, y))
    if type(pieces) is tuple:
        return _prefix(n, a, b, d, pieces, total)

    # A boundary contributes the left prefix minus the right prefix.
    # Combine their coefficients first to cancel unchanged terms.
    _, right = pieces.pop()
    answer = _prefix(n, a, b, d, right, total)
    for end, left in reversed(pieces):
        if left != right:
            answer += _prefix(end, a, b, d, _poly("-", left, right), total)
            right = left
    return answer
