"""Sum piecewise cubic charges with a rounded input.

Use one integer per polynomial. Substitute X = 2**540 and Y = X**4, so
x**i*y**j occupies digit i+4*j. At most 40 leaves imply coefficient
one-norm <= 10000**40 by induction on the expression. Even a difference
of two pieces fits signed 540-bit digits. No rounding occurs in products.

Subtrees return a single packed polynomial when possible, otherwise a
list of (exclusive end, polynomial) runs. Each test introduces at most
four boundaries, even for two isolated roots. At each boundary only the
difference between adjacent polynomials needs a prefix sum.
"""

from math import isqrt
from operator import add, sub, eq, ne, lt, le, gt, ge


_X = 1 << 540
_Y = 1 << 2160
_HALF = _X >> 1
_MASK = _X - 1
_BIAS = ((1 << (13*540)) - 1) // _MASK * _HALF
_LOW = _BIAS >> (8*540)
_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_REVERSE = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">": "<", ">=": "<="}


def _times(p, q):
    # Multiplication by a bare variable is a shift of the digit positions.
    if p == _X:
        return q << 540
    if q == _X:
        return p << 540
    if p == _Y:
        return q << 2160
    if q == _Y:
        return p << 2160
    return p * q


_BINARY = {"+": add, "-": sub, "*": _times}


def _point(e, x, y):
    if type(e) is int:
        return e
    if type(e) is str:
        return x if e == "x" else y
    op = e[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t+v)*t+w, 0) else no, x, y)
    p, q = _point(e[1], x, y), _point(e[2], x, y)
    return p + q if op == "+" else p - q if op == "-" else p * q


def _merge(op, left, right):
    if type(left) is int:
        return [(t, op(left, q)) for t, q in right]
    if type(right) is int:
        return [(t, op(p, right)) for t, p in left]
    runs = []
    i = j = 0
    while i < len(left):
        end, p = left[i]
        stop, q = right[j]
        runs.append((min(end, stop), op(p, q)))
        i += end <= stop
        j += stop <= end
    return runs


def _append(out, stop, part):
    if type(part) is int:
        out.append((stop, part))
    else:
        out.extend(part)


def _plan(e, lo, hi, line):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else line[4]
    op = e[0]
    if op != "if":
        left = _plan(e[1], lo, hi, line)
        right = _plan(e[2], lo, hi, line)
        if type(left) is int and type(right) is int:
            if op == "*":
                return _times(left, right)
            return left + right if op == "+" else left - right
        return _merge(_BINARY[op], left, right)

    _, var, rel, u, v, w, yes, no = e
    if var == "x":
        slope, shift, den = 1, 0, 1
    else:
        slope, shift, den, reverse, _ = line
        if not slope:
            w += (u*shift + v)*shift
            u = v = 0
        elif reverse:
            v = -v

    if not u and not v:
        return _plan(yes if _TEST[rel](w, 0) else no, lo, hi, line)
    # Reduce to a convex sublevel set or its boundary. For integer
    # arguments P < 0 is the same condition as P+1 <= 0.
    if u < 0 or not u and v < 0:
        u, v, w, rel = -u, -v, -w, _REVERSE[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equality = rel in ("==", "!=")
    if rel in ("<", ">="):
        w += 1

    if not u:
        if equality and w % v:
            return _plan(no, lo, hi, line)
        last = (-w) // v
        bands = ((last if equality else None, last+1),)
    else:
        disc = v*v - 4*u*w
        if disc < 0:
            return _plan(no, lo, hi, line)
        root = isqrt(disc)
        width = 2*u
        # (2*u*t+v)**2 <= disc gives the inclusive endpoints directly.
        first = -((v+root)//width)
        last = (root-v)//width
        if first > last:
            return _plan(no, lo, hi, line)
        if equality:
            if root*root != disc:
                return _plan(no, lo, hi, line)
            bands = []
            if (v+root) % width == 0:
                bands.append((first, first+1))
            if root and (root-v) % width == 0:
                bands.append((last, last+1))
        else:
            bands = ((first, last+1),)

    # Pull each half-open band back through the increasing floor. Skipped
    # levels have an empty inverse image. Recurse only on reachable pieces.
    start = lo
    runs = []
    for lower, upper in bands:
        begin = lo if lower is None else max(lo, (den*lower + shift)//slope)
        end = min(hi, (den*upper + shift)//slope)
        if begin >= end:
            continue
        if begin == lo and end == hi:
            return _plan(yes, lo, hi, line)
        if start < begin:
            _append(runs, begin, _plan(no, start, begin, line))
        _append(runs, end, _plan(yes, begin, end, line))
        start = end
    if not runs:
        return _plan(no, lo, hi, line)
    if start < hi:
        _append(runs, hi, _plan(no, start, hi, line))
    return runs


def _prefix(k, p, a, b, d, total):
    # Lower digits together cannot cancel half a unit of a higher digit.
    # Thus bit length below 540*j excludes all powers X**j and above.
    bits = p.bit_length()
    if bits < 540:
        return k*p
    if bits < 1080:
        slope = (p + _HALF) >> 540
        return k * (2 * (p - (slope << 540)) + slope * (k-1)) // 2
    m, h = _MASK, _HALF
    if bits < 2700:
        # No mixed terms or powers of y. Only the first five digits matter.
        z = p + _LOW
        c0, c1 = (z & m)-h, ((z >> 540) & m)-h
        c3, c6 = ((z >> 1080) & m)-h, ((z >> 1620) & m)-h
        cy = (z >> 2160)-h
        if not cy:
            pairs = k*(k-1)//2
            return k*c0 + pairs*(c1+c6*pairs) + c3*pairs*(2*k-1)//3
        return total(k, a, b, d, (c0, c1, cy, c3, 0, 0, c6, 0, 0, 0))
    # Bias all thirteen positions at once to recover negative digits too.
    z = p + _BIAS
    c = ((z & m)-h, ((z >> 540) & m)-h, ((z >> 2160) & m)-h,
         ((z >> 1080) & m)-h, ((z >> 2700) & m)-h, ((z >> 4320) & m)-h,
         ((z >> 1620) & m)-h, ((z >> 3240) & m)-h,
         ((z >> 4860) & m)-h, (z >> 6480)-h)
    return total(k, a, b, d, c)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        if expr == "x":
            return n*(n-1)//2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n == 1:
        return _point(expr, 0, b//d)
    if n <= 4:
        return sum(_point(expr, i, (a*i+b)//d) for i in range(n))
    # Reflect decreasing lines by -floor(z/d) = floor((d-1-z)/d).
    # The first position reaching t
    # on the increasing line is (d*t + shift)//slope.
    y = b//d
    if y == (a*(n-1)+b)//d:
        # Substitute only constants within the original leaf bound.
        line = 0, y, 1, False, y if abs(y) <= 10000 else _Y
    elif a < 0:
        line = -a, b-a-d, d, True, _Y
    else:
        line = a, a-1-b, d, False, _Y
    runs = _plan(expr, 0, n, line)
    if type(runs) is int:
        return _prefix(n, runs, a, b, d, total)
    answer = 0
    end, previous = runs[0]
    for i in range(1, len(runs)):
        stop, p = runs[i]
        if p != previous:
            answer += _prefix(end, previous-p, a, b, d, total)
        end, previous = stop, p
    return answer + _prefix(n, previous, a, b, d, total)
