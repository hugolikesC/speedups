"""Restrict branches before combining piecewise cubics.

A subtree returns one packed polynomial or a sorted list of (exclusive end,
polynomial) pieces. Only live intervals enter a branch. Sibling partitions
merge in order. Each branch introduces at most four boundaries. Summing
polynomial differences takes at most one prefix per distinct boundary,
even where several independent decisions change together.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, ge, gt

_ARITH = {"+": add, "-": sub, "*": mul}
_REL = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_REVERSE = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}

# Kronecker substitution x=B, y=B**4. Degree <= 3 gives distinct slots
# i+4*j. Even substituting an integral line for y, the sum of absolute
# coefficients is <= 10000**40 * (2*10**11)**3. Allow 10000 for each of
# at most 40 leaves. Products of these bounds also dominate addition.
# Three variable factors can each need a multiplier of 2*10**11 since a
# substituted line has norm <= 2*10**15. Even twice the bound is < B/2.
_S = 656
_X = 1 << _S
_Y = 1 << (4 * _S)
_MASK = _X - 1
_HALF = _X // 2
_BIAS5 = ((1 << (5 * _S)) - 1) // _MASK * _HALF
_BIAS13 = ((1 << (13 * _S)) - 1) // _MASK * _HALF


def _sum(value, n, a, b, d, total, last_only=False):
    """Use the whole prefix [0,n) or just its final position."""
    size = value.bit_length()
    if size < _S:
        return value if last_only else n * value
    if size < 2 * _S:
        slope = (value + _HALF) >> _S
        base = value - (slope << _S)
        if last_only:
            return base + slope * (n - 1)
        return n * base + (n * (n - 1) // 2) * slope

    # Adding half a base unit at each position makes all digits unsigned.
    if size < 5 * _S:
        value += _BIAS5
        xy = yy = xxy = xyy = yyy = 0
    else:
        value += _BIAS13
        xy = ((value >> (5 * _S)) & _MASK) - _HALF
        yy = ((value >> (8 * _S)) & _MASK) - _HALF
        xxy = ((value >> (6 * _S)) & _MASK) - _HALF
        xyy = ((value >> (9 * _S)) & _MASK) - _HALF
        yyy = (value >> (12 * _S)) - _HALF
    c = (value & _MASK) - _HALF
    x = ((value >> _S) & _MASK) - _HALF
    y = ((value >> (4 * _S)) & _MASK) - _HALF
    xx = ((value >> (2 * _S)) & _MASK) - _HALF
    xxx = ((value >> (3 * _S)) & _MASK) - _HALF
    if last_only:
        t = n - 1
        z = (a*t + b) // d
        return (c + t*(x + t*(xx + t*xxx))
                + z*(y + t*(xy + t*xxy) + z*(yy + t*xyy + z*yyy)))
    return total(n, a, b, d, (c, x, y, xx, xy, yy, xxx, xxy, xyy, yyy))


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    if e[0] == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        branch = yes if _REL[rel]((u*t + v)*t + w, 0) else no
        return _point(branch, x, y)
    return _ARITH[e[0]](_point(e[1], x, y), _point(e[2], x, y))


def _merge(op, left, right):
    if type(left) is int:
        return [(end, op(left, y)) for end, y in right]
    if type(right) is int:
        return [(end, op(x, right)) for end, x in left]
    out = []
    i = j = 0
    while i < len(left):
        p, x = left[i]
        q, y = right[j]
        out.append((p if p <= q else q, op(x, y)))
        i += p <= q
        j += q <= p
    return out


def _visit(e, lo, hi, env):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else env[0]
    if e[0] != "if":
        left = _visit(e[1], lo, hi, env)
        right = _visit(e[2], lo, hi, env)
        op = _ARITH[e[0]]
        if type(left) is int and type(right) is int:
            return op(left, right)
        return _merge(op, left, right)

    _, var, rel, u, v, w, yes, no = e
    rounded = var == "y"
    if rounded:
        y, a, offset, d = env
        if not a:
            w = (u*y + v)*y + w
            u = v = 0
        elif a < 0:
            # Use increasing -y = floor((-a*x+d-1-b)/d).
            a, v = -a, -v
    if not u and not v:
        return _visit(yes if _REL[rel](w, 0) else no, lo, hi, env)

    # Normalize to a positive leading coefficient and either <= 0 or == 0.
    if u < 0 or (not u and v < 0):
        u, v, w = -u, -v, -w
        rel = _REVERSE[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1
    equality = rel in ("==", "!=")
    if not u:
        q = -w // v
        if equality:
            if q*v != -w:
                return _visit(no, lo, hi, env)
            cuts = (q, q+1)
            yes, no = no, yes
        else:
            cuts = (q+1,)
    else:
        disc = v*v - 4*u*w
        if disc < 0:
            return _visit(no, lo, hi, env)
        s = isqrt(disc)
        m = 2*u
        if equality:
            if s*s != disc:
                return _visit(no, lo, hi, env)
            cuts = []
            for numerator in ((-v-s, -v+s) if s else (-v,)):
                root, rem = divmod(numerator, m)
                if not rem:
                    cuts.extend((root, root+1))
        else:
            # The integer |2*u*t+v| is at most floor(sqrt(disc)).
            cuts = (-((v+s)//m), (s-v)//m + 1)
        yes, no = no, yes

    # 'yes' now denotes the first interval. A level skipped by the floor
    # sequence maps two cuts to the same x. Switch twice without a visit.
    parts = None
    for end in cuts:
        if rounded:
            end = (d*end + offset) // a
        if end >= hi:
            break
        if end > lo:
            piece = _visit(yes, lo, end, env)
            if parts is None:
                parts = []
            if type(piece) is int:
                parts.append((end, piece))
            else:
                parts.extend(piece)
            lo = end
        yes, no = no, yes
    tail = _visit(yes, lo, hi, env)
    if parts is None:
        return tail
    if type(tail) is int:
        parts.append((hi, tail))
    else:
        parts.extend(tail)
    return parts


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n <= 2:
        ans = _point(expr, 0, b // d)
        return ans if n == 1 else ans + _point(expr, 1, (a+b)//d)
    if type(expr) is str:
        if expr == "x":
            return n * (n - 1) // 2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))

    # Substitute an integer slope if the residual stays within [0,d).
    # It suffices to check the endpoints since the residual is affine.
    slope, rem = divmod(a, d)
    base, phase = divmod(b, d)
    if rem*(n-1) + phase < d:
        y = slope*_X + base
    elif (d-rem)*(n-1) <= phase:
        y = (slope+1)*_X + base
    else:
        y = _Y
    offset = a-1-b if a >= 0 else b-a-d
    pieces = _visit(expr, 0, n, (y, 0 if y == base else a, offset, d))
    if type(pieces) is int:
        return _sum(pieces, n, a, b, d, total)

    # A piece [lo,hi) contributes its prefix at hi minus its prefix at lo.
    # At a shared boundary these combine by linearity into one call.
    answer = following = 0
    for i in range(len(pieces) - 1, -1, -1):
        end, value = pieces[i]
        if value == following:
            continue
        # Extend the right polynomial across a singleton and correct its
        # value there. This avoids two large prefixes for an isolated tie.
        if i and pieces[i-1][0] == end-1:
            answer += _sum(value-following, end, a, b, d, total, True)
        else:
            answer += _sum(value-following, end, a, b, d, total)
            following = value
    return answer
