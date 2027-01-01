"""Integrate changes in a piecewise cubic, with a separate affine path.

A subtree stays a scalar or a short coefficient tuple until a visible
branch splits it. Arithmetic merges only the relevant endpoints. At each
endpoint we integrate the difference of neighboring polynomials, so an
unchanged cubic term need not be summed again at every price change.
"""

from math import isqrt
from operator import add, sub, mul, neg, lt, le, eq, ne, ge, gt

_OP = {"+": add, "-": sub, "*": mul, "<": lt, "<=": le,
       "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_PAD = (0,) * 7


def _switches(rel, u, v, w):
    """Truth at minus infinity and the integer positions where it toggles."""
    if u < 0 or (not u and v < 0):
        rel, u, v, w = _FLIP[rel], -u, -v, -w
    if not u:
        if not v:
            return _OP[rel](w, 0), ()
        if rel == "==" or rel == "!=":
            t, rem = divmod(-w, v)
            return rel == "!=", () if rem else (t, t + 1)
        if rel == "<" or rel == ">=":
            return rel == "<", (-(w // v),)
        return rel == "<=", (1 + (-w) // v,)

    # Compare (2*u*t + v)^2 with the discriminant. Strict interior
    # uses one less because the entire expression is integral.
    outside = rel in (">", ">=", "!=")
    disc = v*v - 4*u*w - (rel in ("<", ">="))
    if disc < 0:
        return outside, ()
    r = isqrt(disc)
    den = 2*u
    if rel == "==" or rel == "!=":
        if r*r != disc:
            return outside, ()
        t, rem = divmod(-v-r, den)
        edges = () if rem else (t, t+1)
        if r:
            t, rem = divmod(r-v, den)
            if not rem:
                edges += (t, t+1)
        return outside, edges
    return outside, (-((v+r)//den), (r-v)//den + 1)


def _poly(op, p, q):
    # Scalars need no coefficient vector. Affine triples expand only
    # on a genuine product or when combined with a higher-degree term.
    if type(p) is int:
        if type(q) is int:
            return op(p, q)
        if op is sub:
            return (p-q[0],) + tuple(map(neg, q[1:]))
        p, q = q, p
    if type(q) is int:
        if op is not mul:
            return (op(p[0], q),) + p[1:]
        if not q:
            return 0
        if q == 1:
            return p
        if len(p) == 3:
            return p[0]*q, p[1]*q, p[2]*q
        return tuple(k*q for k in p)
    if op is not mul:
        if len(p) == len(q) == 3:
            return op(p[0], q[0]), op(p[1], q[1]), op(p[2], q[2])
        if len(p) == 3:
            p += _PAD
        if len(q) == 3:
            q += _PAD
        return tuple(map(op, p, q))

    # Degree <= 3 guarantees one affine factor and at most a quadratic
    # for the other. A non-scalar tuple requires a variable in the tree.
    if len(q) == 10:
        p, q = q, p
    a, b, c = q
    f, g, h = p[:3]
    low = f*a, g*a + f*b, h*a + f*c
    if len(p) == 3:
        return low + (g*b, g*c + h*b, h*c, 0, 0, 0, 0)
    j, k, m = p[3:6]
    return low + (j*a + g*b, k*a + g*c + h*b, m*a + h*c,
                  j*b, j*c + k*b, k*c + m*b, m*c)


def _merge(op, left, right):
    if type(left) is not list:
        if type(right) is not list:
            return _poly(op, left, right)
        return [(end, _poly(op, left, v)) for end, v in right]
    if type(right) is not list:
        return [(end, _poly(op, v, right)) for end, v in left]
    out = []
    i = j = 0
    while i < len(left):
        end1, p = left[i]
        end2, q = right[j]
        out.append((min(end1, end2), _poly(op, p, q)))
        i += end1 <= end2
        j += end2 <= end1
    return out


def _point(node, x, y):
    if type(node) is int:
        return node
    if type(node) is str:
        return x if node == "x" else y
    if node[0] == "if":
        _, var, rel, u, v, w, yes, no = node
        z = x if var == "x" else y
        return _point(yes if _OP[rel]((u*z+v)*z+w, 0) else no, x, y)
    return _OP[node[0]](_point(node[1], x, y), _point(node[2], x, y))


def _pieces(node, lo, hi, ctx):
    if type(node) is int:
        return node
    if type(node) is str:
        return (0, 1, 0) if node == "x" else ctx[3]
    if node[0] != "if":
        return _merge(_OP[node[0]], _pieces(node[1], lo, hi, ctx),
                      _pieces(node[2], lo, hi, ctx))

    _, var, rel, u, v, w, yes, no = node
    a, b, d, y = ctx
    if var == "y":
        if type(y) is int:
            chosen = yes if _OP[rel]((u*y+v)*y+w, 0) else no
            return _pieces(chosen, lo, hi, ctx)
        if a < 0:
            # -y = floor((-a*x + d-1-b)/d) is nondecreasing.
            a, b, v = -a, d-1-b, -v
    initial, changes = _switches(rel, u, v, w)
    if not initial:
        yes, no = no, yes
    cuts = []
    for t in changes:
        cut = t if var == "x" else (d*t-b+a-1)//a
        if cut <= lo:
            yes, no = no, yes
        elif cut >= hi:
            break
        elif cuts and cuts[-1] == cut:
            cuts.pop()  # Two toggles at a skipped level cancel.
        else:
            cuts.append(cut)
    if not cuts:
        return _pieces(yes, lo, hi, ctx)
    cuts.append(hi)
    out = []
    for end in cuts:
        child = _pieces(yes, lo, end, ctx)
        if type(child) is list:
            out.extend(child)
        else:
            out.append((end, child))
        lo, yes, no = end, no, yes
    return out


def _area(n, a, b, d):
    # Count the remaining strips from the rightmost column. Each switch
    # of axes reduces the divisor by one Euclidean step.
    q, a = divmod(a, d)
    r, b = divmod(b, d)
    result = n * (q*(n-1) + 2*r) // 2
    while a:
        h, rem = divmod(a*(n-1) + b, d)
        if not h:
            return result
        if h == 1:
            return result + 1 + rem//a
        # Strip j from the top has width 1 + floor((d*j + rem)/a).
        q, step = divmod(d, a)
        r, b = divmod(rem, a)
        result += h * (q*(h-1) + 2*r + 2) // 2
        n, a, d = h, step, a
    return result


def _prefix(n, p, a, b, d, total):
    if type(p) is int:
        return n*p
    if len(p) == 10 and (p[4] or p[5] or p[7] or p[8] or p[9]):
        return total(n, a, b, d, p)
    sx = n*(n-1)//2
    amount = p[0]*n + p[1]*sx
    if len(p) == 10:
        amount += p[3]*sx*(2*n-1)//3 + p[6]*sx*sx
    return amount + p[2]*_area(n, a, b, d) if p[2] else amount


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n*expr
    if type(expr) is str:
        return n*(n-1)//2 if expr == "x" else _area(n, a, b, d)
    if n <= 2:
        first = _point(expr, 0, b//d)
        return first if n == 1 else first + _point(expr, 1, (a+b)//d)
    # For any integer q, y-q*x is a monotone floor. Equal endpoints
    # prove it constant even when a/d is only nearly integral.
    offset = b//d
    step, rem = divmod((a*(n-1)+b)//d - offset, n-1)
    if rem:
        y = (0, 0, 1)
    elif step:
        y = (offset, step, 0)
    else:
        y = offset
    pieces = _pieces(expr, 0, n, (a, b, d, y))
    if type(pieces) is not list:
        return _prefix(n, pieces, a, b, d, total)
    # Summation by parts needs at most one prefix per visible boundary.
    result = 0
    last, poly = pieces[0]
    for end, new in pieces[1:]:
        if poly != new:
            result += _prefix(last, _poly(sub, poly, new), a, b, d, total)
        last, poly = end, new
    return result + _prefix(n, poly, a, b, d, total)
