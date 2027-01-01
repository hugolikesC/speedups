"""Sum piecewise cubics by accumulating changes at exact event positions.

A subtree returns a polynomial or sorted (exclusive end, polynomial) runs.
An outer test clips the domain of each child. Products merge only overlapping
runs. At each boundary we sum the difference between successive polynomials,
so an unchanged expensive rounded term need only be summed once.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}


def _point(node, x, y):
    if type(node) is int:
        return node
    if type(node) is str:
        return x if node == "x" else y
    op = node[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    l = _point(node[1], x, y)
    r = _point(node[2], x, y)
    return l + r if op == "+" else l - r if op == "-" else l * r


def _events(rel, u, v, w, yes, no):
    """Return the starting arm, opposite arm and sorted integer toggles."""
    if u < 0 or (not u and v < 0):
        rel, u, v, w = _FLIP[rel], -u, -v, -w
    if not u:
        if not v:
            return (yes if _TEST[rel](w, 0) else no), None, ()
        if rel in (">", ">=", "=="):
            yes, no = no, yes
        if rel in ("==", "!="):
            t, rem = divmod(-w, v)
            return yes, no, () if rem else (t, t + 1)
        t = (-w) // v + 1 if rel in (">", "<=") else -(w // v)
        return yes, no, (t,)

    # At minus infinity a positive-leading quadratic is positive.
    if rel in ("<", "<=", "=="):
        yes, no = no, yes
    # Compare the integer square (2*u*t + v)**2 to the discriminant.
    disc = v*v - 4*u*w
    if rel in ("<", ">="):
        disc -= 1
    if disc < 0:
        return yes, no, ()
    root = isqrt(disc)
    den = 2*u
    if rel in ("==", "!="):
        if root*root != disc:
            return yes, no, ()
        cuts = []
        for z in ((-root, root) if root else (0,)):
            t, rem = divmod(z - v, den)
            if not rem:
                cuts.extend((t, t+1))
        return yes, no, cuts
    return yes, no, (-((root + v) // den), (root - v) // den + 1)


# Sparse monomial keys are 4*i+5*j for x**i * y**j, unique through degree
# three and additive under multiplication. Keep a scalar as a plain int.
def _combine(op, left, right):
    if type(left) is int and type(right) is int:
        return left + right if op == "+" else left - right if op == "-" else left * right
    if op == "*":
        if type(right) is int:
            left, right = right, left
        if type(left) is int:
            if not left:
                return 0
            return right if left == 1 else {k: left*v for k, v in right.items()}
        out = {}
        for i, u in left.items():
            for j, v in right.items():
                out[i+j] = out.get(i+j, 0) + u*v
        return out
    sign = 1 if op == "+" else -1
    out = {0: left} if type(left) is int else left.copy()
    if type(right) is int:
        out[0] = out.get(0, 0) + sign*right
    else:
        for k, v in right.items():
            out[k] = out.get(k, 0) + sign*v
    return out


def _merge(op, left, right):
    if type(left) is not list:
        if type(right) is not list:
            return _combine(op, left, right)
        return [(end, _combine(op, left, q)) for end, q in right]
    if type(right) is not list:
        return [(end, _combine(op, p, right)) for end, p in left]
    i = j = 0
    result = []
    while i < len(left):
        s, p = left[i]
        t, q = right[j]
        result.append((min(s, t), _combine(op, p, q)))
        i += s <= t
        j += t <= s
    return result


def _build(node, lo, hi, a, b, d, y):
    if type(node) is int:
        return node
    if type(node) is str:
        return {4: 1} if node == "x" else y
    if node[0] != "if":
        left = _build(node[1], lo, hi, a, b, d, y)
        right = _build(node[2], lo, hi, a, b, d, y)
        return _merge(node[0], left, right)

    _, var, rel, u, v, w, yes, no = node
    if var == "y":
        if type(y) is int:
            arm = yes if _TEST[rel]((u*y + v)*y + w, 0) else no
            return _build(arm, lo, hi, a, b, d, y)
        # Make the test variable increasing even for a decreasing line.
        # -floor(z/d) = floor((d-1-z)/d). Keep the original y in the cost.
        if a < 0:
            v = -v
            slope, offset = -a, d - 1 - b
        else:
            slope, offset = a, b
    arm, other, cuts = _events(rel, u, v, w, yes, no)
    runs = []
    for cut in cuts:
        if var == "y":
            cut = (cut*d - offset + slope - 1) // slope
        if cut >= hi:
            break
        # Equal cuts toggle twice with no intervening positions. This also
        # handles a jump in y that skips an entire interval or an exact root.
        if cut > lo:
            chunk = _build(arm, lo, cut, a, b, d, y)
            if type(chunk) is list:
                runs.extend(chunk)
            else:
                runs.append((cut, chunk))
            lo = cut
        arm, other = other, arm
    chunk = _build(arm, lo, hi, a, b, d, y)
    if not runs:
        return chunk
    if type(chunk) is list:
        runs.extend(chunk)
    else:
        runs.append((hi, chunk))
    return runs


def _prefix(stop, p, a, b, d, total):
    if type(p) is int:
        return stop * p
    get = p.get
    c0, c1, c3, c6 = get(0, 0), get(4, 0), get(8, 0), get(12, 0)
    c2, c4, c5 = get(5, 0), get(9, 0), get(10, 0)
    c7, c8, c9 = get(13, 0), get(14, 0), get(15, 0)
    if c2 or c4 or c5 or c7 or c8 or c9:
        return total(stop, a, b, d, (c0, c1, c2, c3, c4, c5, c6, c7, c8, c9))
    pairs = stop * (stop - 1) // 2
    return stop*c0 + pairs*(c1 + c6*pairs) + c3*pairs*(2*stop - 1)//3


def _single(x, delta, a, b, d):
    # A one-position change needs only the value at that position.
    if type(delta) is int:
        return delta
    y = (a*x + b) // d
    value = 0
    for key, coefficient in delta.items():
        degree, j = divmod(key, 4)
        value += coefficient * x**(degree-j) * y**j
    return value


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n <= 2:
        ans = _point(expr, 0, b // d)
        return ans if n == 1 else ans + _point(expr, 1, (a + b) // d)

    y0 = b // d
    # Differences of consecutive floors are two adjacent integers. An
    # integral average means all differences coincide, even on a short span.
    change = (a*(n - 1) + b) // d - y0
    if not change:
        y = y0
    else:
        slope, rem = divmod(change, n - 1)
        y = {5: 1} if rem else {4: slope, 0: y0}
    result = _build(expr, 0, n, a, b, d, y)
    if type(result) is not list:
        return _prefix(n, result, a, b, d, total)

    # The final polynomial covers the whole domain. Crossing each boundary
    # backwards replaces it on a prefix, so each distinct cut costs one sum.
    stop, after = result[-1]
    answer = _prefix(stop, after, a, b, d, total)
    i = len(result) - 2
    while i >= 0:
        stop, before = result[i]
        if before != after:
            delta = _combine("-", before, after)
            # An isolated equality can introduce two opposite jumps only
            # one position apart. Combine them before any large floor sums.
            if i and stop == result[i-1][0] + 1 and result[i-1][1] == after:
                answer += _single(stop - 1, delta, a, b, d)
                i -= 2
                continue
            answer += _prefix(stop, delta, a, b, d, total)
        after = before
        i -= 1
    return answer
