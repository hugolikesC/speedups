"""Sweep only the tests reached on the current path through a pricing rule.

Each reached test may shorten the live interval. A quadratic contributes at
most four possible cuts, including both sides of two isolated equalities.
An inactive subtree contributes none. Polynomials use coordinates relative
to the start of the interval, so even interior spans need only one sum.
"""

from math import isqrt
from operator import add, sub, mul, lt, le, eq, ne, ge, gt

_ARITH = {"+": add, "-": sub, "*": mul}
_COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_REVERSE = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!="}


class _Span:
    __slots__ = ("start", "end", "level", "last", "sign", "slope", "offset", "d", "flat", "step")


def _choose(node, span):
    _, name, rel, u, v, w, yes, no = node
    if yes == no:
        return yes
    if name == "x":
        t, last = span.start, span.end - 1
    else:
        # The level is either y or -y, whichever increases.
        t, last = span.level, span.last
        v *= span.sign
        if span.end <= span.flat:
            last = t

    if t == last or not (u or v):
        return yes if _COMPARE[rel]((u*t + v)*t + w, 0) else no

    # Reduce to a convex or increasing polynomial tested for <= 0 or == 0.
    if u < 0 or (not u and v < 0):
        u, v, w, rel = -u, -v, -w, _REVERSE[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        w += 1

    if rel in ("==", "!="):
        if (u*t + v)*t + w == 0:
            choice, cut = yes, t + 1
        elif not u:
            cut, rem = divmod(-w, v)
            if rem or cut <= t:
                return no
            choice = no
        else:
            disc = v*v - 4*u*w
            if disc < 0:
                return no
            root = isqrt(disc)
            if root * root != disc:
                return no
            for numerator in (-v-root, -v+root):
                cut, rem = divmod(numerator, 2*u)
                if not rem and cut > t:
                    break
            else:
                return no
            choice = no
    elif not u:
        # No crossing remains once we are on the high side of the limit.
        cut = (-w) // v + 1
        if cut <= t:
            return no
        choice = yes
    else:
        # The inside interval satisfies |2*u*t + v| <= floor(sqrt(disc)).
        disc = v*v - 4*u*w
        if disc < 0:
            return no
        radius = isqrt(disc)
        high = (radius-v) // (2*u)
        if t > high:
            return no
        low = -((radius+v) // (2*u))
        if low > high:
            return no
        if t < low:
            choice, cut = no, low
        else:
            choice, cut = yes, high+1

    if cut <= last:
        if name == "y":
            # First position reaching or skipping the next level.
            delta = (cut-t) * span.d - span.offset
            cut = span.start + (delta-1) // span.slope + 1
        if cut < span.end:
            span.end = cut
    return choice


def _expand(node, span):
    # Leaves use z = x - start and r = floor((slope*z + offset)/d).
    # Sparse keys i + 4*j encode z**i * r**j because degree never exceeds 3.
    while type(node) is tuple and node[0] == "if":
        node = _choose(node, span)
    if type(node) is int:
        return node
    if node == "x":
        if span.end == span.start + 1:
            return span.start
        return {0: span.start, 1: 1} if span.start else {1: 1}
    if node == "y":
        y = span.sign * span.level
        if span.end <= span.flat:
            return y
        if span.step:
            # An integral slope needs no residual floor variable.
            return {0: y, 1: span.step} if y else {1: span.step}
        return {0: y, 4: span.sign} if y else {4: span.sign}

    op, left, right = node
    if op == "*":
        if left == 0 or right == 0:
            return 0
        # Visit a conditional zero first so the other factor cannot
        # split a run on which the entire product already vanishes.
        if type(right) is tuple and right[0] == "if" and (right[6] == 0 or right[7] == 0):
            left, right = right, left

    incoming = span.end
    p = _expand(left, span)
    if op == "*" and not p:
        return 0
    if op == "*" and span.end < incoming and type(right) is tuple:
        # A zero on the right can outlast every cut on the left.
        # Restore the incoming limit while checking that factor.
        left_end = span.end
        span.end = incoming
        q = _expand(right, span)
        if not q:
            return 0
        if span.end > left_end:
            span.end = left_end
    else:
        q = _expand(right, span)
    if type(p) is int and type(q) is int:
        return _ARITH[op](p, q)
    if op == "*":
        if not q:
            return 0
        if type(p) is int:
            p, q = q, p
        if type(q) is int:
            if q != 1:
                for key in p:
                    p[key] *= q
            return p
        product = {}
        for i, v in p.items():
            for j, w in q.items():
                product[i+j] = product.get(i+j, 0) + v*w
        return product

    # Every returned dictionary belongs to this subtree alone.
    if type(p) is int:
        p = {0: p} if p else {}
    if type(q) is int:
        p[0] = _ARITH[op](p.get(0, 0), q)
    else:
        sign = 1 if op == "+" else -1
        for i, value in q.items():
            updated = p.get(i, 0) + sign * value
            if updated:
                p[i] = updated
            else:
                p.pop(i, None)
    if not p:
        return 0
    if len(p) == 1 and 0 in p:
        return p[0]
    return p


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return expr * n
    if expr == "x":
        return n*(n-1)//2
    if expr == "y":
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    span = _Span()
    # Reflect decreasing schedules exactly, even for multiples of d.
    span.sign = 1
    if a < 0:
        a, b, span.sign = -a, d-1-b, -1
    span.slope, span.d = a, d
    span.step = span.sign * (a//d) if a >= d and not a % d else 0
    span.last = (a*(n-1)+b) // d
    answer = start = 0
    while start < n:
        span.start, span.end = start, n
        span.level, span.offset = divmod(a*start+b, d)
        span.flat = n if span.level == span.last else start + (d-1-span.offset)//a + 1
        poly = _expand(expr, span)
        size = span.end - start
        if type(poly) is int:
            answer += size * poly
        else:
            get = poly.get
            c0 = get(0, 0)
            if size == 1:
                answer += c0
            else:
                c1, c3, c6 = get(1, 0), get(2, 0), get(3, 0)
                if span.end <= span.flat or max(poly) < 4:
                    # The residual level vanishes up to the next step.
                    pairs = size * (size-1) // 2
                    answer += size*c0 + pairs*(c1 + pairs*c6)
                    if c3:
                        answer += c3 * pairs * (2*size-1) // 3
                else:
                    coeff = (c0, c1, get(4, 0), c3, get(5, 0), get(8, 0),
                             c6, get(6, 0), get(9, 0), get(12, 0))
                    answer += total(size, a, span.offset, d, coeff)
        start = span.end
    return answer
