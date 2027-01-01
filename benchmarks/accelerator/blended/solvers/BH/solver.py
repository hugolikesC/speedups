"""Clip conditions to reachable intervals. At each exclusive end, sum the
prefix of the outgoing polynomial minus the incoming one. Unchanged terms
vanish before any rounded sum is requested.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, ge, gt


_OP = {"+": add, "-": sub, "*": mul}
_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_NEGATE = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}

# Kronecker substitution. x^i y^j occupies digit i+4*j, unique up to
# degree three. A tree with L leaves has coefficient norm at most 10000^L
# by induction on sums and products. L <= 40, so even subtracting two
# polynomials gives magnitudes <= 2*10^160 < 2^533. Use signed digits.
_BITS = 536
_X = 1 << _BITS
_Y = 1 << (4 * _BITS)
_HALF = _X >> 1
_MASK = _X - 1
_SLOT = (0, 1, 3, 6, 2, 4, 7, None, 5, 8, None, None, 9)


def _point(e, x, y):
    while type(e) is tuple:
        op = e[0]
        if op != "if":
            return _OP[op](_point(e[1], x, y), _point(e[2], x, y))
        _, var, rel, u, v, w, yes, no = e
        t = x if var == "x" else y
        e = yes if _TEST[rel]((u*t + v)*t + w, 0) else no
    return x if e == "x" else y if e == "y" else e


def _switches(e, lo, hi, a, b, d):
    _, var, rel, u, v, w, yes, no = e
    if yes == no:
        return yes, no, ()
    if var == "x":
        a, b, d = 1, 0, 1
    elif a < 0:
        # Replace the test variable by -y, an increasing floor line.
        a, b, v = -a, d - 1 - b, -v
    if not a or not (u or v):
        t = b // d
        return (yes if _TEST[rel]((u*t + v)*t + w, 0) else no), None, ()

    # Make the leading coefficient positive. Swapping branches reduces
    # each relation to equality or a nonpositive test on integer values.
    if (u or v) < 0:
        u, v, w = -u, -v, -w
        rel = _NEGATE[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1
    equality = rel in ("==", "!=")
    if not u:
        root, rem = divmod(-w, v)
        if not equality:
            cut = (d * (root + 1) - b + a - 1) // a
            if cut <= lo:
                return no, yes, ()
            return yes, no, (cut,) if cut < hi else ()
        if rem:
            return no, yes, ()
        edges = (root, root + 1)
    else:
        # Complete the square. Only exact integer roots can trigger ==.
        disc = v*v - 4*u*w
        if disc < 0:
            return no, yes, ()
        radius = isqrt(disc)
        width = 2*u
        if equality:
            if radius * radius != disc:
                return no, yes, ()
            edges = []
            numerators = (-v - radius, -v + radius) if radius else (-v,)
            for value in numerators:
                root, rem = divmod(value, width)
                if not rem:
                    edges.extend((root, root + 1))
        else:
            edges = (-((v + radius) // width), (radius - v) // width + 1)

    # Each edge flips the selected branch. Adjacent roots and skipped
    # floor levels can map two flips to the same position, cancelling both.
    cuts = []
    for edge in edges:
        cut = (d * edge - b + a - 1) // a
        if cut >= hi:
            break
        if cut <= lo:
            yes, no = no, yes
        elif cuts and cut == cuts[-1]:
            cuts.pop()
        else:
            cuts.append(cut)
    return no, yes, cuts


def _append(out, end, value):
    if out and out[-1][1] == value:
        out[-1] = end, value
    else:
        out.append((end, value))


def _runs(e, lo, hi, a, b, d):
    # Keep a single polynomial as an integer until a real split occurs.
    if type(e) is not tuple:
        return _X if e == "x" else _Y if e == "y" else e
    op = e[0]
    if op == "if":
        current, other, cuts = _switches(e, lo, hi, a, b, d)
        if not cuts:
            return _runs(current, lo, hi, a, b, d)
        out = []
        for end in (*cuts, hi):
            part = _runs(current, lo, end, a, b, d)
            if type(part) is int:
                _append(out, end, part)
            else:
                for stop, value in part:
                    _append(out, stop, value)
            current, other, lo = other, current, end
        return out[0][1] if len(out) == 1 else out

    left = _runs(e[1], lo, hi, a, b, d)
    if op == "*" and left == 0:
        return 0
    right = _runs(e[2], lo, hi, a, b, d)
    combine = _OP[op]
    if type(left) is int:
        if type(right) is int:
            return combine(left, right)
        return [(end, combine(left, p)) for end, p in right]
    if type(right) is int:
        if op == "*" and not right:
            return 0
        return [(end, combine(p, right)) for end, p in left]

    # Both inputs change. Sweep their ends together and coalesce any
    # adjacent results made equal by cancellation or multiplication.
    i = j = 0
    out = []
    while True:
        x, p = left[i]
        y, q = right[j]
        end = x if x < y else y
        _append(out, end, combine(p, q))
        if end == hi:
            return out[0][1] if len(out) == 1 else out
        if x == end:
            i += 1
        if y == end:
            j += 1


def _coefficients(p):
    # Peel off the y digit directly for affine changes.
    if 4 * _BITS <= p.bit_length() < 5 * _BITS:
        y = (p + (_Y >> 1)) >> (4 * _BITS)
        rest = p - (y << (4 * _BITS))
        if rest.bit_length() < 2 * _BITS:
            x = (rest + _HALF) >> _BITS
            return (rest - (x << _BITS), x, y, 0, 0, 0, 0, 0, 0, 0)
    # Jump to each nonzero signed digit using its lowest set bit.
    coefficients = [0] * 10
    while p:
        digit = ((p & -p).bit_length() - 1) // _BITS
        shift = digit * _BITS
        value = (((p >> shift) + _HALF) & _MASK) - _HALF
        coefficients[_SLOT[digit]] = value
        p -= value << shift
    return tuple(coefficients)


def _prefix(n, a, b, d, p, total):
    bits = p.bit_length()
    if bits < _BITS:
        return n * p
    if bits < 2 * _BITS:
        slope = (p + _HALF) >> _BITS
        return n * (p - (slope << _BITS)) + slope * (n * (n - 1) // 2)
    return total(n, a, b, d, _coefficients(p))


def _flat(lo, hi, y, p):
    # A short run may have only one rounded level. Substitute it and
    # sum the resulting cubic in x directly over this interval.
    c, i, j, ii, ij, jj, iii, iij, ijj, jjj = _coefficients(p)
    c += y * (j + y * (jj + y * jjj))
    i += y * (ij + y * ijj)
    ii += y * iij
    if hi == lo + 1:
        return c + lo * (i + lo * (ii + lo * iii))
    left, right = lo * (lo - 1) // 2, hi * (hi - 1) // 2
    result = c * (hi - lo) + (right - left) * (i + iii * (left + right))
    if ii:
        result += ii * ((right * (2 * hi - 1) - left * (2 * lo - 1)) // 3)
    return result


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if n <= 3:
        answer = _point(expr, 0, b // d)
        if n == 1:
            return answer
        answer += _point(expr, 1, (a + b) // d)
        return answer if n == 2 else answer + _point(expr, 2, (2*a + b) // d)

    runs = _runs(expr, 0, n, a, b, d)
    if type(runs) is int:
        return _prefix(n, a, b, d, runs, total)
    answer = following = 0
    longest = (d - 1) // abs(a) + 1 if a else n
    for i in range(len(runs) - 1, -1, -1):
        end, value = runs[i]
        change = value - following
        if not change:
            continue
        start = runs[i - 1][0] if i else 0
        if end - start <= longest and change.bit_length() >= 4 * _BITS:
            y = (a * start + b) // d
            if end == start + 1 or y == (a * (end - 1) + b) // d:
                # Apply just this local correction. Keep the following
                # polynomial in force to the left, skipping a prefix cut.
                answer += _flat(start, end, y, change)
                continue
        answer += _prefix(end, a, b, d, change, total)
        following = value
    return answer
