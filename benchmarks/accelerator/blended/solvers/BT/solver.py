"""Piecewise cubics from exact integer windows and packed signed coefficients.

Each subtree produces either one integer (a whole polynomial) or a list of
(end, polynomial) runs. A test splits only its active interval. Arithmetic
merges the two ordered runs without reevaluating either side at every cut.
Adjacent runs telescope so only one prefix sum is needed per change.
Each test has at most four cuts, from up to two isolated integer roots.
The total number of runs is bounded by one plus four per test.
"""

from math import isqrt
from operator import add, sub, lt, le, eq, ne, ge, gt


# Substitute x=B, y=B**4. Degree <= 3 gives distinct powers i+4*j.
# At most 40 leaves give coefficient L1 norm <= 10000**40 by induction.
# Even a difference of two such polynomials fits in signed 534-bit lanes.
# Bias each lane before extraction to recover negative digits without carry.
_W = 534
_X = 1 << _W
_Y = 1 << (4 * _W)
_M = _X - 1
_H = _X >> 1
_SHORT = sum(_H << (k*_W) for k in (0, 1, 2, 3, 4))
_FULL = _SHORT + sum(_H << (k*_W) for k in (5, 6, 8, 9, 12))


def _times(p, q):
    # A variable leaf is a pure shift, even when the other side is dense.
    if p is _Y:
        return q << 2136
    if q is _Y:
        return p << 2136
    if p is _X:
        return q << 534
    if q is _X:
        return p << 534
    return p * q


_OP = {"+": add, "-": sub, "*": _times}
_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}


def _prefix(n, word, a, b, d, total):
    # Even with lower lanes subtracted, a nonzero leading lane k has
    # magnitude at least B**k / 2, so shorter words skip high lanes.
    size = word.bit_length()
    if size < _W:
        return n * word
    if size < 2 * _W:
        # Only the constant and x lanes can be present.
        m = (word + _H) >> _W
        return n * (word - (m << _W)) + n * (n-1) // 2 * m
    if word is _Y:
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if size < 5 * _W:
        p = word + _SHORT
        c = ((p & _M) - _H, ((p >> 534) & _M) - _H, (p >> 2136) - _H,
             ((p >> 1068) & _M) - _H, 0, 0, ((p >> 1602) & _M) - _H, 0, 0, 0)
    else:
        p = word + _FULL
        c = ((p & _M) - _H, ((p >> 534) & _M) - _H, ((p >> 2136) & _M) - _H,
             ((p >> 1068) & _M) - _H, ((p >> 2670) & _M) - _H,
             ((p >> 4272) & _M) - _H, ((p >> 1602) & _M) - _H,
             ((p >> 3204) & _M) - _H, ((p >> 4806) & _M) - _H, (p >> 6408) - _H)
    return total(n, a, b, d, c)


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    if e[0] == "if":
        _, var, rel, u, v, w, yes, no = e
        z = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*z + v)*z + w, 0) else no, x, y)
    p, q = _point(e[1], x, y), _point(e[2], x, y)
    return p * q if e[0] == "*" else _OP[e[0]](p, q)


def _windows(u, v, w, equality):
    """Integer levels with q <= 0 or q == 0 for positive leading term."""
    if not u:
        if not equality:
            return ((None, (-w)//v + 1),)
        root, rem = divmod(-w, v)
        return () if rem else ((root, root+1),)

    # q(t) <= 0 iff |2*u*t + v| <= floor(sqrt(discriminant)).
    discr = v*v - 4*u*w
    if discr < 0:
        return ()
    s = isqrt(discr)
    den = 2*u
    lo, hi = -((s+v)//den), (s-v)//den + 1
    if equality:
        if s*s != discr:
            return ()
        if (s+v) % den:
            return () if (s-v) % den else ((hi-1, hi),)
        if (s-v) % den:
            return ((lo, lo+1),)
        if hi-lo > 2:
            return ((lo, lo+1), (hi-1, hi))
    return ((lo, hi),)


def _extend(out, runs, end):
    if type(runs) is int:
        out.append((end, runs))
    else:
        out.extend(runs)


def _walk(e, left, right, line):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else line[3]
    if e[0] != "if":
        f = _OP[e[0]]
        p = _walk(e[1], left, right, line)
        if f is _times and p == 0:
            return 0
        q = _walk(e[2], left, right, line)
        if type(p) is int:
            if type(q) is int:
                return f(p, q)
            return [(end, f(p, value)) for end, value in q]
        if type(q) is int:
            return [(end, f(value, q)) for end, value in p]
        out = []
        j = 0
        for end, value in p:
            while q[j][0] < end:
                out.append((q[j][0], f(value, q[j][1])))
                j += 1
            out.append((end, f(value, q[j][1])))
            if q[j][0] == end:
                j += 1
        return out

    _, var, rel, u, v, w, yes, no = e
    rounded = var == "y"
    if rounded:
        a, b, d, _, reverse = line
        if reverse:
            v = -v
        if not a:
            z = b // d
            w += (u*z + v)*z
            u = v = 0
    if not (u or v):
        return _walk(yes if _TEST[rel](w, 0) else no, left, right, line)

    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    # Complements let us keep only equality and <=. On integers q < 0
    # is equivalent to q + 1 <= 0, even for nonintegral roots.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1
    out = []
    cursor = left
    for lo, hi in _windows(u, v, w, rel in ("==", "!=")):
        # Pull both level boundaries back through the nondecreasing floor.
        # A skipped level has two identical cuts and produces no run.
        if rounded:
            if lo is not None:
                lo = -((b-d*lo)//a)
            hi = -((b-d*hi)//a)
        if lo is None or lo < left:
            lo = left
        if hi > right:
            hi = right
        if lo >= hi:
            continue
        if lo == left and hi == right:
            return _walk(yes, left, right, line)
        if cursor < lo:
            _extend(out, _walk(no, cursor, lo, line), lo)
        _extend(out, _walk(yes, lo, hi, line), hi)
        cursor = hi
    if not out:
        return _walk(no, left, right, line)
    if cursor < right:
        _extend(out, _walk(no, cursor, right, line), right)
    return out


def solve(n, a, b, d, expr, total):
    """Sum all active polynomial pieces using only exact integer arithmetic."""
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        if expr == "x":
            return n * (n-1) // 2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n <= 3:
        result = _point(expr, 0, b//d)
        if n > 1:
            result += _point(expr, 1, (a+b)//d)
        if n > 2:
            result += _point(expr, 2, (2*a+b)//d)
        return result

    # Fold affordable affine substitutions within the same leaf norm bound.
    y = _Y
    if a % d == 0:
        slope, offset = a//d, b//d
        if abs(slope) + abs(offset) <= 10000:
            y = slope*_X + offset
    # Only test coordinates are reflected. The expression still uses y.
    # -floor(t/d) = floor((d-1-t)/d), including negative t.
    line = (-a, d-1-b, d, y, True) if a < 0 else (a, b, d, y, False)
    pieces = _walk(expr, 0, n, line)
    if type(pieces) is int:
        return _prefix(n, pieces, a, b, d, total)

    # At a shared endpoint sum the old prefix minus the new prefix.
    # Linearity lets one callback process that coefficient difference.
    result = 0
    end, word = pieces[0]
    for stop, following in pieces[1:]:
        if word != following:
            result += _prefix(end, word-following, a, b, d, total)
        end, word = stop, following
    return result + _prefix(n, word, a, b, d, total)
