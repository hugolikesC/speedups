"""Split only the active domain of each branch and integrate coefficient jumps.

A subtree returns an integer, a sparse polynomial, or a list of (end, value)
runs, only allocating runs for an actual switch. Siblings merge their ordered
ends locally. A long branch-free sibling is expanded once. At an internal
boundary we sum the left polynomial minus the right over a single prefix,
so even unrelated neighboring formulas need just one floor sum per cut.
Each test changes truth at most four times (two isolated integer roots).
Merging never creates new cut positions, so B tests need at most 4*B+1
prefixes regardless of the number of positions or intervening y levels.
"""

from math import isqrt
from operator import lt, le, eq, ne, ge, gt

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_INVERT = {">=": "<", ">": "<=", "!=": "=="}

# A monomial has code 4*degree + exponent of y. Valid products add codes.
_X = {4: 1}
_Y = {5: 1}
_INDEX = (0, 0, 0, 0, 1, 2, 0, 0, 3, 4, 5, 0, 6, 7, 8, 9)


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
    return p * q if op == "*" else p + q if op == "+" else p - q


def _combine(op, p, q):
    if type(p) is int and type(q) is int:
        return p * q if op == "*" else p + q if op == "+" else p - q
    if op == "*":
        if type(q) is int:
            p, q = q, p
        if type(p) is int:
            if not p:
                return 0
            if p == 1:
                return q
            return {i: p*v for i, v in q.items()}
        out = {}
        for i, v in p.items():
            for j, w in q.items():
                out[i+j] = out.get(i+j, 0) + v*w
        return out

    out = {0: p} if type(p) is int else p.copy()
    sign = 1 if op == "+" else -1
    if type(q) is int:
        out[0] = out.get(0, 0) + sign*q
    else:
        for j, w in q.items():
            out[j] = out.get(j, 0) + sign*w
    return out


def _merge(op, left, right):
    if type(left) is not list:
        if type(right) is not list:
            return _combine(op, left, right)
        return [(r, _combine(op, left, p)) for r, p in right]
    if type(right) is not list:
        return [(r, _combine(op, p, right)) for r, p in left]
    out = []
    i = j = 0
    while i < len(left):
        u, p = left[i]
        v, q = right[j]
        out.append((min(u, v), _combine(op, p, q)))
        i += u <= v
        j += v <= u
    return out


def _switches(rel, u, v, w, yes, no):
    # Normalize to a positive leading coefficient and one of <, <=, ==.
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if rel in _INVERT:
        yes, no, rel = no, yes, _INVERT[rel]
    if not u:
        if rel != "==":
            return yes, no, ((-w - (rel == "<")) // v + 1,)
        t, rem = divmod(-w, v)
        return no, yes, () if rem else (t, t + 1)

    # For integral t, (2ut+v)^2 - discriminant = 4u*q(t).
    disc = v*v - 4*u*w
    bound = disc - (rel == "<")
    if bound < 0:
        return no, yes, ()
    root = isqrt(bound)
    twice = 2*u
    if rel == "==":
        if root*root != disc:
            return no, yes, ()
        low, lr = divmod(-v - root, twice)
        high, hr = divmod(-v + root, twice)
        cuts = () if lr else (low, low + 1)
        if root and not hr:
            cuts += (high, high + 1)
        return no, yes, cuts
    low = -((v + root) // twice)
    high = (root - v) // twice
    return no, yes, () if low > high else (low, high + 1)


def _plan(e, lo, hi, a, b, d):
    if type(e) is int:
        return e
    if type(e) is str:
        return _X if e == "x" else (_Y if a else b)
    if hi == lo + 1:
        return _point(e, lo, (a*lo+b)//d)
    if e[0] != "if":
        p = _plan(e[1], lo, hi, a, b, d)
        if e[0] == "*" and p == 0:
            return 0
        q = _plan(e[2], lo, hi, a, b, d)
        return _merge(e[0], p, q)

    _, var, rel, u, v, w, yes, no = e
    if var == "y":
        if not a:
            w, u, v = (u*b + v)*b + w, 0, 0
        elif a < 0:
            # Work in -y = floor((-a*x + d-1-b)/d) for this test only.
            v = -v
            slope, offset = -a, d - 1 - b
        else:
            slope, offset = a, b
    if not u and not v:
        return _plan(yes if _TEST[rel](w, 0) else no, lo, hi, a, b, d)

    active, other, levels = _switches(rel, u, v, w, yes, no)
    if len(levels) == 1:
        # Linear thresholds need neither a cut list nor a merge scan.
        t = levels[0]
        end = t if var == "x" else -((offset - t*d) // slope)
        if end <= lo or end >= hi:
            return _plan(other if end <= lo else active, lo, hi, a, b, d)
        left = _plan(active, lo, end, a, b, d)
        right = _plan(other, end, hi, a, b, d)
        out = left if type(left) is list else [(end, left)]
        if type(right) is list:
            out.extend(right)
        else:
            out.append((hi, right))
        return out

    cuts = []
    for t in levels:
        end = t if var == "x" else -((offset - t*d) // slope)
        if end >= hi:
            break
        if end <= lo:
            active, other = other, active
        elif cuts and cuts[-1] == end:
            cuts.pop()  # Adjacent roots or levels skipped by a steep slope.
        else:
            cuts.append(end)
    if not cuts:
        return _plan(active, lo, hi, a, b, d)
    out = []
    cuts.append(hi)
    for end in cuts:
        part = _plan(active, lo, end, a, b, d)
        if type(part) is list:
            out.extend(part)
        else:
            out.append((end, part))
        active, other = other, active
        lo = end
    return out


def _jump(end, p, q, a, b, d, total):
    if type(p) is int and type(q) is int:
        return end*(p - q)
    c = [0]*10
    if type(p) is int:
        c[0] = p
    else:
        for i, v in p.items():
            c[_INDEX[i]] = v
    if type(q) is int:
        c[0] -= q
    else:
        for i, v in q.items():
            c[_INDEX[i]] -= v
    return total(end, a, b, d, tuple(c))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n*expr
    if n <= 3:
        answer = _point(expr, 0, b//d)
        if n > 1:
            answer += _point(expr, 1, (a+b)//d)
        if n > 2:
            answer += _point(expr, 2, (2*a+b)//d)
        return answer
    # A monotone rounded line with equal endpoint values is constant.
    if -d < a < d and b//d == (a*(n-1)+b)//d:
        a, b, d = 0, b//d, 1
    plan = _plan(expr, 0, n, a, b, d)
    if type(plan) is not list:
        return _jump(n, plan, 0, a, b, d, total)
    answer = previous = 0
    for end, poly in reversed(plan):
        if poly != previous:
            answer += _jump(end, poly, previous, a, b, d, total)
            previous = poly
    return answer
