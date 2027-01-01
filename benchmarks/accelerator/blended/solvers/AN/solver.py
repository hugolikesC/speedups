"""Split only active branches and sum changes between adjacent pieces.

Linear tests need at most one cut for order and two for equality or its
complement. Quadratics need at most four. Merging takes the union, so work stays
bounded by expression size even if a line has trillions of distinct values.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne

_COMPARE = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge}
_FLIP = {"==": "==", "!=": "!=", "<": ">", ">": "<", "<=": ">=", ">=": "<="}


def _at(t, x, y):
    if type(t) is int:
        return t
    if type(t) is str:
        return x if t == "x" else y
    op = t[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = t
        z = x if var == "x" else y
        return _at(yes if _COMPARE[rel]((u*z+v)*z+w, 0) else no, x, y)
    left = _at(t[1], x, y)
    right = _at(t[2], x, y)
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


# Sparse polynomials use key i + 4*j for x**i * y**j. Valid degree
# never exceeds three, so adding keys multiplies monomials without carry.
def _poly(op, left, right):
    # Keep prices and other scalar branches as plain integers.
    if type(left) is int:
        if type(right) is int:
            if op == "*":
                return left * right
            return left + right if op == "+" else left - right
        if op == "*":
            return {i: left*v for i, v in right.items()} if left else 0
        left = {0: left}
    elif type(right) is int:
        if op == "*":
            return {i: right*v for i, v in left.items()} if right else 0
        out = left.copy()
        out[0] = out.get(0, 0) + (right if op == "+" else -right)
        return out
    if op == "*":
        out = {}
        for i, a in left.items():
            for j, b in right.items():
                k = i + j
                out[k] = out.get(k, 0) + a*b
        return out
    out = left.copy()
    sign = 1 if op == "+" else -1
    for k, v in right.items():
        out[k] = out.get(k, 0) + sign*v
    return out


# A subtree with no active split returns one polynomial, otherwise
# a sorted list of (exclusive end, polynomial). Share the unsplit side.
def _join(op, left, right):
    if type(left) is not list:
        return [(end, _poly(op, left, r)) for end, r in right]
    if type(right) is not list:
        return [(end, _poly(op, l, right)) for end, l in left]
    i = j = 0
    out = []
    while i < len(left):
        left_end, p = left[i]
        right_end, q = right[j]
        out.append((min(left_end, right_end), _poly(op, p, q)))
        i += left_end <= right_end
        j += right_end <= left_end
    return out


def _roots(u, v, w, equality):
    # Positive leading coefficient. Complete the square over integers.
    disc = v*v - 4*u*w
    if disc < 0:
        return ()
    r = isqrt(disc)
    den = 2*u
    if not equality:
        return (-((v+r)//den), (r-v)//den + 1)
    if r*r != disc:
        return ()
    cuts = []
    for z in (-v-r, -v+r) if r else (-v,):
        t, rem = divmod(z, den)
        if rem == 0:
            cuts.extend((t, t+1))
    return cuts


def _cross(k, a, b, d):
    # First x with y >= k, or -y >= k on a descending line.
    if a > 0:
        return (k*d - b + a - 1)//a
    return (b + (k-1)*d)//(-a) + 1


def _build(t, lo, hi, a, b, d):
    if type(t) is int:
        return t
    if type(t) is str:
        if t == "x":
            return {1: 1}
        return {4: 1} if a else b
    if hi == lo + 1:
        return _at(t, lo, (a*lo+b)//d)
    op = t[0]
    if op != "if":
        left = _build(t[1], lo, hi, a, b, d)
        right = _build(t[2], lo, hi, a, b, d)
        if type(left) is not list and type(right) is not list:
            return _poly(op, left, right)
        return _join(op, left, right)

    _, var, rel, u, v, w, yes, no = t
    rounded = var == "y"
    if rounded:
        if not a:
            test = (u*b+v)*b+w
            return _build(yes if _COMPARE[rel](test, 0) else no, lo, hi, a, b, d)
        # Use -y as the increasing coordinate for decreasing lines.
        if a < 0:
            v = -v
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]

    # Normalize to equality or <= 0, swapping arms for the complement.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equal = rel == "==" or rel == "!="
    if rel == "<" or rel == ">=":
        w += 1
    if u:
        cuts = _roots(u, v, w, equal)
    elif not v:
        take = w == 0 if equal else w <= 0
        return _build(yes if take else no, lo, hi, a, b, d)
    elif equal:
        k, rem = divmod(-w, v)
        cuts = () if rem else (k, k+1)
    else:
        # Handle a linear inequality directly, often without a list.
        cut = 1 + (-w)//v
        if rounded:
            cut = _cross(cut, a, b, d)
        if cut <= lo:
            return _build(no, lo, hi, a, b, d)
        if cut >= hi:
            return _build(yes, lo, hi, a, b, d)
        first = _build(yes, lo, cut, a, b, d)
        last = _build(no, cut, hi, a, b, d)
        if type(first) is not list:
            first = [(cut, first)]
        if type(last) is list:
            first.extend(last)
        else:
            first.append((hi, last))
        return first

    # Each cut toggles the active arm, starting with 'no'. Equal
    # mapped cuts skip an empty interval when y jumps over a root.
    pieces = []
    for cut in cuts:
        if rounded:
            cut = _cross(cut, a, b, d)
        if cut >= hi:
            break
        if cut > lo:
            piece = _build(no, lo, cut, a, b, d)
            if type(piece) is not list:
                pieces.append((cut, piece))
            else:
                pieces.extend(piece)
            lo = cut
        yes, no = no, yes
    last = _build(no, lo, hi, a, b, d)
    if not pieces:
        return last
    if type(last) is not list:
        pieces.append((hi, last))
    else:
        pieces.extend(last)
    return pieces


def _prefix(n, a, b, d, poly, total):
    if type(poly) is int:
        return n * poly
    if len(poly) <= 2 and 1 in poly and (len(poly) == 1 or 0 in poly):
        return n * (2*poly.get(0, 0) + (n-1)*poly[1]) // 2
    get = poly.get
    return total(n, a, b, d, (
        get(0, 0), get(1, 0), get(4, 0), get(2, 0), get(5, 0),
        get(8, 0), get(3, 0), get(6, 0), get(9, 0), get(12, 0)))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n <= 3:
        return sum(_at(expr, x, (a*x+b)//d) for x in range(n))
    if not a or b//d == (a*(n-1)+b)//d:
        a, b, d = 0, b//d, 1
    runs = _build(expr, 0, n, a, b, d)
    if type(runs) is not list:
        return _prefix(n, a, b, d, runs, total)
    # For [0,k) at price P then [k,n) at Q, charge Q everywhere
    # and P-Q up to k. Each change takes at most one prefix sum.
    end, previous = runs[0]
    result = 0
    for stop, poly in runs[1:]:
        if previous != poly:
            result += _prefix(end, a, b, d, _poly("-", previous, poly), total)
        end, previous = stop, poly
    return result + _prefix(n, a, b, d, previous, total)
