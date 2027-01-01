"""Compile active intervals, then sum only the change at each boundary.

Constants stay integers. Other polynomials use the callback's coefficient
order. Only an expression with a switch inside its current range needs
a list of (exclusive end, polynomial) pairs. No plan survives the call.
"""

from math import isqrt
from operator import add, sub, mul, neg, lt, le, gt, ge, eq, ne

_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
_OP = {"+": add, "-": sub, "*": mul}
_TEST = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _point(e, x, y):
    while type(e) is tuple:
        if e[0] != "if":
            return _OP[e[0]](_point(e[1], x, y), _point(e[2], x, y))
        _, axis, rel, u, v, w, yes, no = e
        t = x if axis == "x" else y
        e = yes if _TEST[rel]((u*t+v)*t+w, 0) else no
    if type(e) is int:
        return e
    return x if e == "x" else y


def _combine(op, p, q):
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
        if p is _X:
            return (0, q, 0, 0, 0, 0, 0, 0, 0, 0)
        if p is _Y:
            return (0, 0, q, 0, 0, 0, 0, 0, 0, 0)
        return tuple(q * c for c in p)
    if op is not mul:
        return tuple(map(op, p, q))

    # Two tuple operands each have syntactic degree at least one.
    # At most one can be quadratic. Put the linear factor first.
    if q is _X or q is _Y or p[3] or p[4] or p[5]:
        p, q = q, p
    a, b, c, d, e, f = q[:6]
    if p is _X:
        return (0, a, 0, b, c, 0, d, e, f, 0)
    if p is _Y:
        return (0, 0, a, 0, b, c, 0, d, e, f)
    i, j, k = p[:3]
    return (i*a, i*b+j*a, i*c+k*a, i*d+j*b, i*e+j*c+k*b, i*f+k*c,
            j*d, j*e+k*d, j*f+k*e, k*f)


def _switches(u, v, w, rel, yes, no):
    """Return the first arm, alternate arm and ordered integer switch points."""
    if not u and not v:
        return (yes if _TEST[rel](w, 0) else no), None, ()
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equality = rel in ("==", "!=")
    strict = rel in ("<", ">=")
    if not u:
        if not equality:
            stop = -(w // v) if strict else (-w) // v + 1
            return yes, no, (stop,)
        root, rem = divmod(-w, v)
        return no, yes, () if rem else (root, root+1)

    # 4*u*P(t) = (2*u*t+v)^2 - discriminant. For strict comparison
    # the largest allowed integer square is one below the discriminant.
    disc = v*v - 4*u*w - strict
    if disc < 0:
        return no, yes, ()
    radius = isqrt(disc)
    den = 2*u
    if not equality:
        return no, yes, (-((v+radius)//den), (radius-v)//den + 1)
    if radius*radius != disc:
        return no, yes, ()
    root, rem = divmod(-v-radius, den)
    cuts = () if rem else (root, root+1)
    if radius:
        root, rem = divmod(radius-v, den)
        if not rem:
            cuts += (root, root+1)
    return no, yes, cuts


def _pieces(e, lo, hi, line):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else line[3]
    if e[0] != "if":
        p = _pieces(e[1], lo, hi, line)
        q = _pieces(e[2], lo, hi, line)
        op = _OP[e[0]]
        if type(p) is not list:
            if type(q) is not list:
                return _combine(op, p, q)
            return [(end, _combine(op, p, value)) for end, value in q]
        if type(q) is not list:
            return [(end, _combine(op, value, q)) for end, value in p]
        out = []
        i = j = 0
        while i < len(p):
            left, lval = p[i]
            right, rval = q[j]
            out.append((min(left, right), _combine(op, lval, rval)))
            i += left <= right
            j += right <= left
        return out

    _, axis, rel, u, v, w, yes, no = e
    if axis == "y":
        a, b, d, y = line
        if type(y) is int:
            arm = yes if _TEST[rel]((u*y+v)*y+w, 0) else no
            return _pieces(arm, lo, hi, line)
        if a < 0:
            # Use -y as the increasing test variable. Keep y in the cost.
            a, b, v = -a, d-1-b, -v
    arm, other, cuts = _switches(u, v, w, rel, yes, no)
    if axis == "y" and a > d and len(cuts) > 1:
        # Skipping a whole interval can send its two ends to one x.
        # Cancel these pairs before compiling either side of the test.
        mapped = []
        for level in cuts:
            index = (level*d - b + a - 1) // a
            if mapped and mapped[-1] == index:
                mapped.pop()
            else:
                mapped.append(index)
        axis, cuts = "x", mapped
    out = None
    for cut in cuts:
        if axis == "y":
            cut = (cut*d - b + a - 1) // a
        if cut >= hi:
            break
        # Coincident cuts toggle without a segment.
        if cut > lo:
            if out is None:
                out = []
            part = _pieces(arm, lo, cut, line)
            if type(part) is list:
                out.extend(part)
            else:
                out.append((cut, part))
            lo = cut
        arm, other = other, arm
    part = _pieces(arm, lo, hi, line)
    if out is None:
        return part
    if type(part) is list:
        out.extend(part)
    else:
        out.append((hi, part))
    return out


def _at(c, x, y):
    base, ax, ay, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (base + x*(ax + x*(xx + x*xxx))
            + y*(ay + x*(xy + x*xxy) + y*(yy + x*xyy + y*yyy)))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n <= 2:
        first = _point(expr, 0, b//d)
        return first if n == 1 else first + _point(expr, 1, (a+b)//d)
    y = _Y
    if -d < a < d and b//d == (a*(n-1)+b)//d:
        y = b//d
    pieces = _pieces(expr, 0, n, (a, b, d, y))
    if type(pieces) is not list:
        return n*pieces if type(pieces) is int else total(n, a, b, d, pieces)

    # Linearity makes two adjacent prefix calls at k a single call
    # with the difference of their weights. Common terms cancel here.
    acc = 0
    spans = iter(pieces)
    end, prev = next(spans)
    for stop, p in spans:
        if p != prev:
            diff = _combine(sub, prev, p)
            if stop == end + 1:
                # Extend the preceding polynomial through a one-point
                # exception, then correct just that point. Equality tests
                # can now cost zero extra prefix sums even at huge indices.
                acc -= diff if type(diff) is int else _at(diff, end, (a*end+b)//d)
                end = stop
                continue
            if type(diff) is int:
                acc += end * diff
            else:
                acc += total(end, a, b, d, diff)
        end, prev = stop, p
    return acc + (n*prev if type(prev) is int else total(n, a, b, d, prev))
