"""Exact integer totals of degree-eight piecewise polynomials."""

from math import isqrt


# At most 48 leaves. A polynomial with L leaves has coefficient absolute
# sum below 2**(20*L). A signed digit therefore fits in 961 binary places.
_SHIFT = 961
_HALF = 1 << (_SHIFT - 1)
_X = 1 << _SHIFT


def _append(parts, node, lo, hi):
    if lo < hi:
        value = _pieces(node, lo, hi)
        if type(value) is int:
            parts.append((hi, value))
        else:
            parts.extend(value)


def _choose(node, lo, hi):
    _, relation, a, b, c, yes, no = node
    if relation == "==" or relation == "!=":
        if relation == "!=":
            yes, no = no, yes
        if a:
            if a < 0:
                a, b, c = -a, -b, -c
            disc = b*b - 4*a*c
            if disc < 0:
                return _pieces(no, lo, hi)
            radius = isqrt(disc)
            if radius*radius != disc:
                return _pieces(no, lo, hi)
            candidates = (-b - radius, -b + radius)
            divisor = 2*a
        elif b:
            candidates = (-c,)
            divisor = b
        else:
            return _pieces(yes if c == 0 else no, lo, hi)

        parts = []
        for numerator in candidates:
            root, rem = divmod(numerator, divisor)
            if not rem and lo <= root < hi:
                _append(parts, no, lo, root)
                _append(parts, yes, root, root+1)
                lo = root + 1
        if not parts:
            return _pieces(no, lo, hi)
        _append(parts, no, lo, hi)
        return parts

    # Reduce to a*x*x + b*x + c <= 0. Integer strictness costs one unit.
    if relation == "<" or relation == ">=":
        c += 1
    if relation[0] == ">":
        yes, no = no, yes
    if a < 0:
        a, b, c = -a, -b, 1-c
        yes, no = no, yes
    if a:
        disc = b*b - 4*a*c
        if disc < 0:
            return _pieces(no, lo, hi)
        # (2*a*x + b)**2 <= disc gives the exact inclusive integer band.
        radius = isqrt(disc)
        start = -((b + radius) // (2*a))
        stop = (radius - b) // (2*a) + 1
    elif b > 0:
        start, stop = lo, (-c)//b + 1
    elif b < 0:
        start, stop = -(c//b), hi
    else:
        return _pieces(yes if c <= 0 else no, lo, hi)

    if start <= lo and hi <= stop:
        return _pieces(yes, lo, hi)
    if stop <= lo or start >= hi or stop <= start:
        return _pieces(no, lo, hi)
    parts = []
    _append(parts, no, lo, start)
    _append(parts, yes, max(lo, start), min(hi, stop))
    _append(parts, no, stop, hi)
    return parts


def _join(op, left, right, hi):
    # A single polynomial can be applied to every span without a merge.
    if type(right) is int:
        if op == "-":
            return [(end, value - right) for end, value in left]
        left, right = right, left
    if type(left) is int:
        if op == "+":
            return [(end, left + value) for end, value in right]
        if op == "-":
            return [(end, left - value) for end, value in right]
        if left == _X:
            return [(end, value << _SHIFT) for end, value in right]
        if not left:
            return 0
        return [(end, left * value) for end, value in right]

    # Zip the two ordered streams at their common refinement.
    i = j = 0
    result = []
    while True:
        a, u = left[i]
        b, v = right[j]
        end = a if a < b else b
        value = u + v if op == "+" else u - v if op == "-" else u * v
        result.append((end, value))
        if end == hi:
            return result
        if a == end:
            i += 1
        if b == end:
            j += 1


def _pieces(node, lo, hi):
    # A plain integer encodes a polynomial at X on the entire interval.
    # Otherwise each pair gives an exclusive end and its polynomial.
    if type(node) is int:
        return node
    if type(node) is str:
        return _X
    op = node[0]
    if op == "if":
        return _choose(node, lo, hi)
    u = _pieces(node[1], lo, hi)
    if op == "*" and not u:
        return 0
    v = _pieces(node[2], lo, hi)
    if type(u) is int and type(v) is int:
        if op == "+":
            return u + v
        if op == "-":
            return u - v
        if u == _X:
            return v << _SHIFT
        if v == _X:
            return u << _SHIFT
        return u * v
    return _join(op, u, v, hi)


def _higher(t, c):
    # Prefix sums of x**2 through x**8 for 0 <= x < t.
    z = t * (t-1)
    w = z * (2*t-1)
    s = c[0] * (w // 6)
    d = len(c)
    if d > 1:
        zz = z*z
        s += c[1] * (zz // 4)
        if d > 2:
            s += c[2] * (w * (3*z-1) // 30)
        if d > 3:
            s += c[3] * (zz * (2*z-1) // 12)
        if d > 4:
            s += c[4] * (w * (3*zz-3*z+1) // 42)
        if d > 5:
            s += c[5] * (zz * (3*zz-4*z+2) // 24)
        if d > 6:
            s += c[6] * (w * ((5*z-10)*zz+9*z-3) // 90)
    return s


def _total(p, lo, hi):
    length = hi - lo
    if p.bit_length() < _SHIFT:
        return length * p
    # Round to the nearest multiple of X to peel off a signed coefficient.
    q = (p + _HALF) >> _SHIFT
    result = length * (p - (q << _SHIFT))
    linear = (lo + hi - 1) * length // 2
    if q.bit_length() < _SHIFT:
        return result + q * linear
    p = (q + _HALF) >> _SHIFT
    result += (q - (p << _SHIFT)) * linear
    higher = []
    while p:
        q = (p + _HALF) >> _SHIFT
        higher.append(p - (q << _SHIFT))
        p = q
    if length == 1:
        # Evaluate only after extracting the coefficients. Substituting
        # a large index during packing would invalidate the digit bound.
        value = 0
        for coefficient in reversed(higher):
            value = value * lo + coefficient
        return result + value * lo * lo
    result += _higher(hi, higher)
    if lo:
        result -= _higher(lo, higher)
    return result


def solve(n, expr):
    if n == 0:
        return 0
    pieces = _pieces(expr, 0, n)
    if type(pieces) is int:
        return _total(pieces, 0, n)
    start = answer = 0
    for end, poly in pieces:
        answer += _total(poly, start, end)
        start = end
    return answer
