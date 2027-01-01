"""Project tests onto x, then sum changes in the selected cubic.

Each quadratic contributes at most four cuts, even after projection
through a decreasing floor. A tree with 39 tests can therefore generate
at most 157 intervals regardless of the number of positions.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, gt, ge, eq, ne

_OP = {"+": add, "-": sub, "*": mul,
       "<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}

# Encode a cubic at X = 2**660 and Y = X**4. Exponents i+4*j are distinct.
# For L leaves and degree D, the sum of absolute coefficients is at most
# 10000**L * (2*10**11)**D, even if y is replaced by an exact affine line.
# The bound multiplies for products and dominates both summands together.
# L <= 40 and D <= 3 put even a difference of two cubics below 2**646.
_BITS = 660
_X = 1 << _BITS
_Y_SHIFT = 4 * _BITS
_Y = 1 << _Y_SHIFT
_HALF = _X >> 1
_MASK = _X - 1
_BIAS = (((1 << (13 * _BITS)) - 1) // _MASK) * _HALF
_LOW_BIAS = _BIAS >> (8 * _BITS)
_SHIFTS = tuple(i * _BITS for i in (0, 1, 4, 2, 5, 8, 3, 6, 9, 12))


def _product(p, q):
    # Multiplication by a variable only moves coefficient slots.
    if p == _Y:
        return q << _Y_SHIFT
    if q == _Y:
        return p << _Y_SHIFT
    if p == _X:
        return q << _BITS
    if q == _X:
        return p << _BITS
    return p * q


def _switches(u, v, w, rel, yes, no):
    """Ordered integer transitions and the two subtrees to alternate."""
    if (u or v) < 0:
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if rel in (">=", ">", "!="):
        yes, no = no, yes
    equal = rel in ("==", "!=")
    strict = rel in ("<", ">=")
    if not u:
        if not equal:
            return ((-w - strict) // v + 1,), yes, no
        root, rem = divmod(-w, v)
        return (() if rem else (root, root + 1)), no, yes

    # For u > 0, 4*u times the polynomial is (2*u*t + v)^2 - disc.
    # Strict negativity subtracts one from the allowed integer square.
    disc = v * v - 4 * u * w - strict
    if disc < 0:
        return (), no, yes
    radius = isqrt(disc)
    width = 2 * u
    if not equal:
        start = -((v + radius) // width)
        stop = (radius - v) // width + 1
        return (start, stop), no, yes
    points = []
    if radius * radius == disc:
        for num in ((-v - radius, -v + radius) if radius else (-v,)):
            root, rem = divmod(num, width)
            if not rem:
                points.extend((root, root + 1))
    return points, no, yes


def _merge(op, left, right):
    # A plain integer represents one polynomial over the entire interval.
    if type(left) is int:
        return [(end, op(left, q)) for end, q in right]
    if type(right) is int:
        return [(end, op(p, right)) for end, p in left]
    out = []
    i = j = 0
    while i < len(left):
        u, p = left[i]
        v, q = right[j]
        out.append((min(u, v), op(p, q)))
        i += u <= v
        j += v <= u
    return out


def _pieces(node, lo, hi, env):
    """Return a packed polynomial or runs of (exclusive end, polynomial)."""
    if type(node) is not tuple:
        if type(node) is int:
            return node
        return _X if node == "x" else env[3]
    if node[0] != "if":
        left = _pieces(node[1], lo, hi, env)
        right = _pieces(node[2], lo, hi, env)
        op = _product if node[0] == "*" else _OP[node[0]]
        if type(left) is int and type(right) is int:
            return op(left, right)
        return _merge(op, left, right)

    _, var, rel, u, v, w, yes, no = node
    slope, offset, divisor, y = env
    if var == "y":
        if slope == 0:
            w = (u * y + v) * y + w
            u = v = 0
        elif slope < 0:
            # Use increasing -y = floor((-a*x + d-1-b)/d) for tests only.
            v = -v
    if not (u or v):
        return _pieces(yes if _OP[rel](w, 0) else no, lo, hi, env)
    cuts, current, other = _switches(u, v, w, rel, yes, no)
    out = []
    for cut in cuts:
        if var == "y":
            cut = (divisor * cut + offset) // abs(slope)
        if cut >= hi:
            break
        if cut > lo:
            child = _pieces(current, lo, cut, env)
            if type(child) is int:
                out.append((cut, child))
            else:
                out.extend(child)
            lo = cut
        # Skipped y levels can give duplicate cuts. Toggle for each.
        current, other = other, current
    rest = _pieces(current, lo, hi, env)
    if not out:
        return rest
    if type(rest) is int:
        out.append((hi, rest))
    else:
        out.extend(rest)
    return out


def _prefix(length, a, b, d, p, total):
    # The guard bits let the bit length rule out high terms cheaply.
    # A nonzero digit at position k forces at least k*_BITS bits.
    bits = p.bit_length()
    if bits < _BITS:
        return p * length
    if bits < 2 * _BITS:
        slope = (p + _HALF) >> _BITS
        base = p - (slope << _BITS)
        return length * (2 * base + slope * (length - 1)) // 2
    # Bias each slot so that negative coefficients cannot borrow across it.
    if bits < 5 * _BITS:
        p += _LOW_BIAS
        c0 = (p & _MASK) - _HALF
        c1 = ((p >> _BITS) & _MASK) - _HALF
        c3 = ((p >> (2 * _BITS)) & _MASK) - _HALF
        c6 = ((p >> (3 * _BITS)) & _MASK) - _HALF
        c2 = (p >> _Y_SHIFT) - _HALF
        if not c2:
            t = length * (length - 1) // 2
            return length * c0 + t * (c1 + t * c6) + t * (2 * length - 1) * c3 // 3
        return total(length, a, b, d, (c0, c1, c2, c3, 0, 0, c6, 0, 0, 0))
    p += _BIAS
    coeffs = tuple(((p >> k) & _MASK) - _HALF for k in _SHIFTS)
    return total(length, a, b, d, coeffs)


def _point(node, x, y):
    if type(node) is not tuple:
        if type(node) is int:
            return node
        return x if node == "x" else y
    if node[0] == "if":
        _, var, rel, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _OP[rel]((u * t + v) * t + w, 0) else no, x, y)
    return _OP[node[0]](_point(node[1], x, y), _point(node[2], x, y))


def solve(n, a, b, d, expr, total):
    if n == 0:
        return 0
    if type(expr) is not tuple:
        if type(expr) is int:
            return n * expr
        if expr == "x":
            return n * (n - 1) // 2
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n <= 2:
        start = _point(expr, 0, b // d)
        return start if n == 1 else start + _point(expr, 1, (a + b) // d)

    # A monotone floor with equal endpoints stays constant throughout.
    initial = b // d
    change = (a * (n - 1) + b) // d - initial
    if not change:
        env = (0, 0, d, initial)
    else:
        # Each individual step is floor(a/d) or ceil(a/d). An integer
        # average therefore means every step has exactly that value.
        step, rem = divmod(change, n - 1)
        y = _Y if rem else (step << _BITS) + initial
        # The first position reaching t on the increasing axis is
        # (d*t + offset) // abs(a), incorporating the ceiling adjustment.
        offset = a - 1 - b if a > 0 else -a - d + b
        env = (a, offset, d, y)
    runs = _pieces(expr, 0, n, env)
    if type(runs) is int:
        return _prefix(n, a, b, d, runs, total)

    # At each boundary the two adjacent prefix sums combine by linearity.
    # Identical pieces cost nothing and a constant difference is immediate.
    ans = 0
    end, prev = runs[0]
    for stop, curr in runs[1:]:
        if curr != prev:
            ans += _prefix(end, a, b, d, prev - curr, total)
        end, prev = stop, curr
    return ans + _prefix(n, a, b, d, prev, total)
