"""Merge sorted runs of cubic polynomials, then sum their changes.

Each fixed branch is a polynomial packed into one signed integer. A run
stream stores exclusive ends. Unsplit formulas use a single integer.
Each test adds at most four distinct boundaries because both variables
are monotone. At most 39 tests fit, so even a merge of all boundaries
needs at most 157 runs, independently of the number of rows.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, ge, gt


_OPS = {"+": add, "-": sub, "*": mul}
_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}

# Slot i+4*j represents x**i * y**j. No multiplication can reach x**4.
# On a fixed branch the coefficient absolute sum is at most 10000**L
# for L leaves, by induction on sums and products. L <= 40. Even the
# difference of two such polynomials has coefficients smaller than 2**539.
_X = 1 << 540
_Y = 1 << 2160
_HALF = _X >> 1
_MASK = _X - 1
_INDEX = (0, 1, 3, 6, 2, 4, 7, None, 5, 8, None, None, 9)


def _prefix(end, poly, a, b, d, total):
    bits = poly.bit_length()
    if bits < 540:
        return end * poly
    if bits < 2160:
        # No y term survived. Use the power sums of x directly without
        # building a ten-element coefficient vector or reducing the line.
        pairs = end * (end - 1) // 2
        z = poly + _HALF
        value = end * ((z & _MASK) - _HALF)
        z >>= 540
        if bits < 1080:
            return value + pairs * z
        z += _HALF
        value += pairs * ((z & _MASK) - _HALF)
        z = (z >> 540) + _HALF
        squares = pairs * (2 * end - 1) // 3
        return value + squares * ((z & _MASK) - _HALF) + pairs * pairs * (z >> 540)
    # Skip empty slots via the lowest set bit. Bias before shifting to
    # extract a signed digit even if its neighbours have opposite signs.
    weights = [0] * 10
    slot = 0
    while poly:
        skip = ((poly & -poly).bit_length() - 1) // 540
        slot += skip
        biased = (poly >> (540 * skip)) + _HALF
        weights[_INDEX[slot]] = (biased & _MASK) - _HALF
        poly = biased >> 540
        slot += 1
    return total(end, a, b, d, tuple(weights))


def _combine(op, left, right):
    if type(left) is int:
        return [(end, op(left, value)) for end, value in right]
    if type(right) is int:
        if not right:
            return 0 if op is mul else left
        return [(end, op(value, right)) for end, value in left]

    # Both streams cover exactly the same interval. Advance both on ties.
    out = []
    i = j = 0
    while i < len(left):
        p, x = left[i]
        q, y = right[j]
        if p <= q:
            out.append((p, op(x, y)))
            i += 1
        else:
            out.append((q, op(x, y)))
        if q <= p:
            j += 1
    return out


def _runs(node, lo, hi, line):
    if type(node) is int:
        return node
    if node == "x":
        return _X
    if node == "y":
        return line[3]
    if node[0] != "if":
        op = _OPS[node[0]]
        left = _runs(node[1], lo, hi, line)
        if not left and op is mul:
            return 0
        right = _runs(node[2], lo, hi, line)
        if type(left) is int and type(right) is int:
            return op(left, right)
        return _combine(op, left, right)

    _, var, rel, u, v, w, yes, no = node
    # Invert a boundary t >= k to x >= ceil((k*d-b)/a).
    # For a falling line use -y = floor((-a*x+d-1-b)/d) in the test.
    if var == "y":
        a, b, d, _ = line
        if a < 0:
            a, b, v = -a, d - 1 - b, -v
        elif a == 0:
            t = b // d
            take = _TEST[rel]((u * t + v) * t + w, 0)
            return _runs(yes if take else no, lo, hi, line)

    # Reduce all comparisons to equality or <= 0 with positive leading
    # coefficient. Strict negativity of an integer means it is at most -1.
    exact = rel == "==" or rel == "!="
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel == "<" or rel == ">=":
        w += 1
    if u < 0 or (not u and v < 0):
        u, v, w = -u, -v, -w
        if not exact:
            w += 1
            yes, no = no, yes

    if not u:
        if not v:
            take = w == 0 if exact else w <= 0
            return _runs(yes if take else no, lo, hi, line)
        if exact:
            root, rem = divmod(-w, v)
            if rem:
                return _runs(no, lo, hi, line)
            cuts = (root, root + 1)
            yes, no = no, yes
        else:
            cuts = ((-w) // v + 1,)
    else:
        # Completing the square gives (2*u*t+v)**2 <= discriminant.
        disc = v * v - 4 * u * w
        if disc < 0:
            return _runs(no, lo, hi, line)
        root = isqrt(disc)
        den = 2 * u
        if exact:
            if root * root != disc:
                return _runs(no, lo, hi, line)
            cuts = ()
            p, r = divmod(-v - root, den)
            if not r:
                cuts = (p, p + 1)
            if root:
                q, r = divmod(root - v, den)
                if not r:
                    cuts += (q, q + 1)
        else:
            cuts = (-((root + v) // den), (root - v) // den + 1)
        yes, no = no, yes

    # The first expression now applies below the first cut. Equal cuts
    # still toggle twice when a jump in y skips an entire interval.
    out = []
    for cut in cuts:
        end = cut if var == "x" else (cut * d - b + a - 1) // a
        if end >= hi:
            break
        if end > lo:
            part = _runs(yes, lo, end, line)
            if type(part) is int:
                out.append((end, part))
            else:
                out.extend(part)
            lo = end
        yes, no = no, yes
    part = _runs(yes, lo, hi, line)
    if not out:
        return part
    if type(part) is int:
        out.append((hi, part))
    else:
        out.extend(part)
    return out


def _point(node, x, y):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node == "y":
        return y
    if node[0] == "if":
        _, var, rel, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u * t + v) * t + w, 0) else no, x, y)
    return _OPS[node[0]](_point(node[1], x, y), _point(node[2], x, y))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if expr == "y":
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n == 1:
        return _point(expr, 0, b // d)
    if n == 2:
        return _point(expr, 0, b // d) + _point(expr, 1, (a + b) // d)
    # An integral slope makes the entire line affine. Substitute it when
    # its coefficient norm fits the same budget as one constant leaf.
    y = _Y
    if not a % d:
        slope, offset = a // d, b // d
        if abs(slope) + abs(offset) <= 10000:
            y = slope * _X + offset
    runs = _runs(expr, 0, n, (a, b, d, y))
    if type(runs) is int:
        return _prefix(n, runs, a, b, d, total)
    # Prefix sums are linear. At an internal boundary integrate only
    # the difference, cancelling unchanged terms before invoking total.
    answer = after = 0
    for end, value in reversed(runs):
        if value != after:
            answer += _prefix(end, value - after, a, b, d, total)
            after = value
    return answer
