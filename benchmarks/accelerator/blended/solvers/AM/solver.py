"""Expand a sum into sparse monomials that each expire at one prefix.

A key encodes 16*(n-stop) + i + 4*j for x**i * y**j on [0, stop).
Full-length terms therefore use small codes 0 through 12. Multiplication
adds the low codes without carry because the total degree is at most three.
The shorter prefix wins. This handles overlapping conditions without sorting
events or rebuilding the whole polynomial between consecutive changes.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne

_COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_SLOT = (0, 1, 3, 6, 2, 4, 7, None, 5, 8, None, None, 9)


def _point(t, x, y):
    if type(t) is int:
        return t
    if type(t) is str:
        return x if t == "x" else y
    op = t[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = t
        z = x if var == "x" else y
        return _point(yes if _COMPARE[rel]((u*z+v)*z+w, 0) else no, x, y)
    l = _point(t[1], x, y)
    r = _point(t[2], x, y)
    return l * r if op == "*" else l + r if op == "+" else l - r


def _add(left, right, sign):
    for key, c in right.items():
        value = left.get(key, 0) + sign * c
        if value:
            left[key] = value
        else:
            del left[key]
    return left


def _product(left, right):
    if not left or not right:
        return {}
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        (i, a), = left.items()
        if i < 16:
            if not i and a == 1:
                return right
            return {i + j: a * b for j, b in right.items()}
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + (j & 15) if i > j else j + (i & 15)
            value = result.get(key, 0) + a * b
            if value:
                result[key] = value
            else:
                del result[key]
    return result


def _window(mask, lo, hi, n, slope, shift, d):
    # For increasing t, the first position with t >= k is (k*d+shift)//slope.
    # A jump may skip the entire interval, or make two intervals adjacent.
    start = 0 if lo is None else (lo*d + shift) // slope
    stop = (hi*d + shift) // slope
    if start >= stop or start >= n or stop <= 0:
        return
    end = 0 if stop >= n else (n - stop) << 4
    mask[end] = 1
    if start > 0:
        begin = (n - start) << 4
        if begin in mask:
            del mask[begin]
        else:
            mask[begin] = -1


def _expand(t, n, a, b, d):
    if type(t) is int:
        return {0: t} if t else {}
    if type(t) is str:
        if t == "x":
            return {1: 1}
        if a:
            return {4: 1}
        return {0: b} if b else {}
    op = t[0]
    if op != "if":
        _, lhs, rhs = t
        if op == "*":
            # Scale a fresh expansion in place. A literal factor requires
            # neither its own dictionary nor a product of two dictionaries.
            if type(rhs) is int:
                lhs, rhs = rhs, lhs
            if type(lhs) is int:
                if not lhs:
                    return {}
                scaled = _expand(rhs, n, a, b, d)
                if lhs != 1:
                    for key in scaled:
                        scaled[key] *= lhs
                return scaled
        left = _expand(lhs, n, a, b, d)
        if op == "*" and not left:
            return {}
        right = _expand(rhs, n, a, b, d)
        if op == "*":
            return _product(left, right)
        return _add(left, right, 1 if op == "+" else -1)

    _, var, rel, u, v, w, yes, no = t
    if var == "x":
        slope, shift, divisor = 1, 0, 1
    elif not a:
        w = (u*b+v)*b+w
        u = v = 0
    elif a > 0:
        slope, shift, divisor = a, a-1-b, d
    else:
        # Test the increasing value -y = floor((-a*x+d-1-b)/d).
        slope, shift, divisor = -a, b-a-d, d
        v = -v
    if not (u or v):
        return _expand(yes if _COMPARE[rel](w, 0) else no, n, a, b, d)

    # Reduce to an upward quadratic or increasing line and one of <, <=, ==.
    if u < 0 or (not u and v < 0):
        u, v, w = -u, -v, -w
        rel = _FLIP[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equal = rel in ("==", "!=")
    strict = rel in ("<", ">=")
    mask = {}
    if not u:
        if equal:
            root, rem = divmod(-w, v)
            if not rem:
                _window(mask, root, root+1, n, slope, shift, divisor)
        else:
            hi = (-w - strict) // v + 1
            _window(mask, None, hi, n, slope, shift, divisor)
    else:
        # (2*u*t+v)**2 <= discriminant. Strictness lowers the integer
        # bound by one. Equality requires an exact square and exact roots.
        disc = v*v - 4*u*w - strict
        if disc >= 0:
            r = isqrt(disc)
            twice = 2*u
            if not equal:
                lo = -((v+r)//twice)
                hi = (r-v)//twice + 1
                _window(mask, lo, hi, n, slope, shift, divisor)
            elif r*r == disc:
                root, rem = divmod(-v-r, twice)
                if not rem:
                    _window(mask, root, root+1, n, slope, shift, divisor)
                if r:
                    root, rem = divmod(r-v, twice)
                    if not rem:
                        _window(mask, root, root+1, n, slope, shift, divisor)
    if not mask:
        return _expand(no, n, a, b, d)
    inside = _expand(yes, n, a, b, d)
    if len(mask) == 1 and 0 in mask:
        return inside
    outside = _expand(no, n, a, b, d)
    delta = _add(inside, outside, -1)
    return _add(outside, _product(mask, delta), 1)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n*(n-1)//2
    if n <= 3:
        answer = _point(expr, 0, b // d)
        if n > 1:
            answer += _point(expr, 1, (a+b) // d)
        if n > 2:
            answer += _point(expr, 2, (2*a+b) // d)
        return answer

    # A monotone line with matching endpoints never changes. Substitute
    # the constant immediately, including in all tests on y.
    first = b // d
    if first == (a*(n-1)+b) // d:
        a, b, d = 0, first, 1
    terms = _expand(expr, n, a, b, d)
    answer = 0
    rounded = {}
    for key, c in terms.items():
        m = n - (key >> 4)
        code = key & 15
        if code == 0:
            answer += c * m
        elif code < 4:
            pairs = m*(m-1)//2
            if code == 1:
                answer += c * pairs
            elif code == 2:
                answer += c * (pairs*(2*m-1)//3)
            else:
                answer += c * pairs*pairs
        else:
            weights = rounded.get(m)
            if weights is None:
                weights = rounded[m] = [0]*10
            weights[_SLOT[code]] = c
    for m, weights in rounded.items():
        answer += total(m, a, b, d, tuple(weights))
    return answer
