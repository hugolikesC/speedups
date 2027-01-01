"""Integrate a piecewise cubic as changes of polynomial at integer cuts.

Scalars stay integers and symbols have shared, immutable coefficient tuples.
Only a branch that actually splits its input range needs a list of pieces.
One predicate adds at most four cuts. Merging takes their union, so even
nested products have at most four pieces per predicate plus one overall.
"""
from math import isqrt
from operator import lt, le, eq, ne, ge, gt

def _validate(n, a, b, d, expr):
    if type(n) is not int or type(a) is not int or type(b) is not int or type(d) is not int:
        raise TypeError("use plain integers for length, slope, offset and divisor")
    if not 0 <= n <= 10**15:
        raise ValueError("length must be in 0..10**15")
    if abs(a) > 10**15 or abs(b) > 10**15 or not 1 <= d <= 10**15:
        raise ValueError("use a signed line within 10**15 and divisor in 1..10**15")
    count = 0

    def visit(node, level):
        nonlocal count
        count += 1
        if level > 18 or count > 79:
            raise ValueError("expression exceeds 18 levels or 79 nodes")
        if type(node) is int:
            if abs(node) > 10000:
                raise ValueError("constant magnitude exceeds 10000")
            return 0
        if type(node) is str:
            if node not in ("x", "y"):
                raise ValueError("expected x or y")
            return 1
        if type(node) is not tuple:
            raise TypeError("expected a plain tuple, integer or variable")
        if not node:
            raise ValueError("empty expression")
        op = node[0]
        if type(op) is not str:
            raise TypeError("operator must be a plain string")
        if op == "if":
            if len(node) != 8:
                raise ValueError("a test needs a variable, relation, three coefficients and two outcomes")
            if type(node[1]) is not str or type(node[2]) is not str:
                raise TypeError("expected a plain variable and relation")
            if node[1] not in ("x", "y") or node[2] not in ("<", "<=", "==", "!=", ">=", ">"):
                raise ValueError("unsupported test")
            for v in node[3:6]:
                if type(v) is not int:
                    raise TypeError("test coefficients must be plain integers")
                if abs(v) > 10**30:
                    raise ValueError("test coefficient magnitude exceeds 10**30")
        elif op not in ("+", "-", "*") or len(node) != 3:
            raise ValueError("use a binary sum, difference, product or a test")
        p, q = visit(node[-2], level+1), visit(node[-1], level+1)
        degree = p+q if op == "*" else max(p, q)
        if degree > 3:
            raise ValueError("polynomial degree exceeds three")
        return degree

    visit(expr, 1)


def tiered_sum(n, a, b, d, expr):
    """Sum a checked expression in x and y=(a*x+b)//d over 0 <= x < n."""
    _validate(n, a, b, d, expr)
    from .rounded import _solve as total
    return _solve(n, a, b, d, expr, total)


_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    op = e[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    p = _point(e[1], x, y)
    q = _point(e[2], x, y)
    return p + q if op == "+" else p - q if op == "-" else p * q


def _op(op, p, q):
    if type(p) is int:
        if type(q) is int:
            return p + q if op == "+" else p - q if op == "-" else p * q
        if op == "+":
            return (p + q[0],) + q[1:] if p else q
        if op == "-":
            return (p-q[0], -q[1], -q[2], -q[3], -q[4], -q[5],
                    -q[6], -q[7], -q[8], -q[9])
        p, q = q, p
    if type(q) is int:
        if op != "*":
            return (p[0] + (q if op == "+" else -q),) + p[1:] if q else p
        if not q:
            return 0
        if q == 1:
            return p
        if p is _X:
            return (0, q, 0, 0, 0, 0, 0, 0, 0, 0)
        if p is _Y:
            return (0, 0, q, 0, 0, 0, 0, 0, 0, 0)
        return (p[0]*q, p[1]*q, p[2]*q, p[3]*q, p[4]*q, p[5]*q,
                p[6]*q, p[7]*q, p[8]*q, p[9]*q)
    if op == "+":
        return (p[0]+q[0], p[1]+q[1], p[2]+q[2], p[3]+q[3], p[4]+q[4],
                p[5]+q[5], p[6]+q[6], p[7]+q[7], p[8]+q[8], p[9]+q[9])
    if op == "-":
        return (p[0]-q[0], p[1]-q[1], p[2]-q[2], p[3]-q[3], p[4]-q[4],
                p[5]-q[5], p[6]-q[6], p[7]-q[7], p[8]-q[8], p[9]-q[9])

    # Every tuple came from a positive syntactic degree. In a product
    # of two tuples at least one factor is affine and neither is cubic.
    if q is _X or q is _Y or p[3] or p[4] or p[5]:
        p, q = q, p
    c, x, y, xx, xy, yy = q[:6]
    if p is _X:
        return (0, c, 0, x, y, 0, xx, xy, yy, 0)
    if p is _Y:
        return (0, 0, c, 0, x, y, 0, xx, xy, yy)
    k, s, t = p[:3]
    return (k*c, k*x+s*c, k*y+t*c, k*xx+s*x, k*xy+s*y+t*x, k*yy+t*y,
            s*xx, s*xy+t*xx, s*yy+t*xy, t*yy)


def _combine(op, p, q):
    if type(p) is not list:
        return [(end, _op(op, p, v)) for end, v in q]
    if type(q) is not list:
        return [(end, _op(op, u, q)) for end, u in p]
    out = []
    i = j = 0
    while i < len(p):
        a, u = p[i]
        b, v = q[j]
        out.append((a if a < b else b, _op(op, u, v)))
        i += a <= b
        j += b <= a
    return out


def _tree(e, lo, hi, a, b, d, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else y
    if hi == lo + 1:
        return _point(e, lo, (a*lo+b)//d)
    op = e[0]
    if op != "if":
        p = _tree(e[1], lo, hi, a, b, d, y)
        if op == "*" and p == 0:
            return 0
        q = _tree(e[2], lo, hi, a, b, d, y)
        if type(p) is list or type(q) is list:
            return _combine(op, p, q)
        return _op(op, p, q)

    _, var, rel, u, v, w, yes, no = e
    if var == "y":
        if type(y) is int:
            w, u, v = (u*y + v)*y + w, 0, 0
        elif a < 0:
            # Use the increasing variable -y = floor((-a*x+d-1-b)/d).
            v = -v
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if not u and not v:
        return _tree(yes if _TEST[rel](w, 0) else no, lo, hi, a, b, d, y)

    # Begin in 'no' at minus infinity and toggle at each integer cut.
    # An equality can have two isolated hits, each with a start and end.
    if rel == "==" or rel == "!=":
        if rel == "!=":
            yes, no = no, yes
        if not u:
            t, rem = divmod(-w, v)
            cuts = () if rem else (t, t+1)
        else:
            disc = v*v - 4*u*w
            cuts = ()
            r = isqrt(disc) if disc >= 0 else -1
            if r*r == disc:
                roots = (-v-r, -v+r) if r else (-v,)
                for num in roots:
                    t, rem = divmod(num, 2*u)
                    if not rem:
                        cuts += (t, t+1)
    elif not u:
        if rel == "<" or rel == "<=":
            yes, no = no, yes
        cuts = (-(w//v) if rel == "<" or rel == ">=" else (-w)//v+1,)
    else:
        # On integers, q < 0 iff q+1 <= 0. Completing the square gives
        # the inclusive band -r <= 2*u*t+v <= r with an integer radius.
        if rel == ">" or rel == ">=":
            yes, no = no, yes
        if rel == "<" or rel == ">=":
            w += 1
        disc = v*v - 4*u*w
        if disc < 0:
            return _tree(no, lo, hi, a, b, d, y)
        r = isqrt(disc)
        cuts = (-((r+v)//(2*u)), (r-v)//(2*u)+1)

    # Project the threshold to its first x. If a step skips an entire
    # band, coincident toggles cancel without splitting the child tree.
    if var == "y" and cuts:
        slope, offset = (a, b) if a > 0 else (-a, d-1-b)
        if len(cuts) == 1:
            cuts = (-((offset-d*cuts[0])//slope),)
        else:
            mapped = []
            for t in cuts:
                x = -((offset-d*t)//slope)
                if mapped and x == mapped[-1]:
                    mapped.pop()
                else:
                    mapped.append(x)
            cuts = mapped
    out = None
    for t in cuts:
        if t >= hi:
            break
        if t > lo:
            part = _tree(no, lo, t, a, b, d, y)
            if out is None:
                out = []
            if type(part) is list:
                out.extend(part)
            else:
                out.append((t, part))
            lo = t
        yes, no = no, yes
    part = _tree(no, lo, hi, a, b, d, y)
    if out is None:
        return part
    if type(part) is list:
        out.extend(part)
    else:
        out.append((hi, part))
    return out


def _value(p, x, y):
    if type(p) is int:
        return p
    c, u, v, h, i, j, f, g, r, s = p
    return c + x*(u+x*(h+x*f)) + y*(v+x*(i+x*g)+y*(j+x*r+y*s))


def _solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    y = b // d
    if n <= 2:
        first = _point(expr, 0, y)
        return first if n == 1 else first + _point(expr, 1, (a+b)//d)
    # If the two endpoint floors define an integer slope, subtract that
    # line. The remaining affine numerator is in [0,d) at both ends,
    # hence everywhere. This removes y even for a nonintegral a/d.
    step, drift = divmod((a*(n-1)+b)//d - y, n-1)
    if drift:
        y = _Y
    elif step:
        y = (y, step, 0, 0, 0, 0, 0, 0, 0, 0)
    pieces = _tree(expr, 0, n, a, b, d, y)
    if type(pieces) is not list:
        return pieces*n if type(pieces) is int else total(n, a, b, d, pieces)

    # At each boundary charge a single prefix of the difference. Extend
    # the preceding polynomial over singleton exceptions and correct just
    # their actual value, avoiding a pair of long sums for equality tests.
    result = pos = previous = 0
    for end, p in pieces:
        if p != previous:
            if end == pos + 1:
                y = (a*pos+b)//d
                result += _value(p, pos, y) - _value(previous, pos, y)
            else:
                if pos:
                    change = _op("-", previous, p)
                    result += change*pos if type(change) is int else total(pos, a, b, d, change)
                previous = p
        pos = end
    return result + (previous*n if type(previous) is int else total(n, a, b, d, previous))
