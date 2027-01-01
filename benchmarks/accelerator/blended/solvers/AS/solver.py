"""Sum independent changes without expanding every combination of branches.

A term with key 16*t + i + 4*j denotes x**i * y**j on [0,t), zero
elsewhere. Addition combines terms at shared endpoints. Multiplication
intersects two prefixes by taking their shorter length. Hence each test
can introduce only its own endpoints, even inside a product.
"""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}
_INDEX = (0, 1, 3, 6, 2, 4, 7, 0, 5, 8, 0, 0, 9)


def _point(node, x, y):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node == "y":
        return y
    if node[0] == "if":
        _, var, op, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _TEST[op]((u*t + v)*t + w, 0) else no, x, y)
    op, left, right = node
    p, q = _point(left, x, y), _point(right, x, y)
    if op == "+":
        return p + q
    return p - q if op == "-" else p * q


def _add(left, right, sign=1):
    for k, v in right.items():
        value = left.get(k, 0) + sign * v
        if value:
            left[k] = value
        else:
            left.pop(k, None)
    return left


def _product(left, right):
    result = {}
    for i, v in left.items():
        for j, w in right.items():
            # Degree at most three prevents a carry between exponents.
            key = i + (j & 15) if i < j else j + (i & 15)
            value = result.get(key, 0) + v * w
            if value:
                result[key] = value
            else:
                result.pop(key, None)
    return result


def _branch(node, ctx):
    end, a, b, d = ctx
    _, var, op, u, v, w, yes, no = node
    if var == "x":
        a = 0  # Cut positions already use x coordinates.
    elif not a:
        y = b // d
        return _form(yes if _TEST[op]((u*y + v)*y + w, 0) else no, ctx)
    elif a < 0:
        # Use the increasing variable -y = floor((-a*x+d-1-b)/d).
        a, b, v = -a, d - 1 - b, -v

    if (u or v) < 0:
        u, v, w = -u, -v, -w
        op = _FLIP[op]
    if not u and not v:
        return _form(yes if _TEST[op](w, 0) else no, ctx)

    # Reduce to one of <, <= or == with positive leading coefficient.
    if op in (">", ">=", "!="):
        yes, no = no, yes
    equality = op in ("==", "!=")
    strict = op in ("<", ">=")
    if not u and not equality:
        # A linear inequality contributes only one prefix.
        cut = (-w - strict) // v + 1
        if a:
            cut = (cut*d - b + a - 1) // a
        if cut <= 0:
            return _form(no, ctx)
        pos = cut << 4
        if pos >= end:
            return _form(yes, ctx)
        if type(yes) is int and type(no) is int:
            return {pos: yes - no, end: no}
        return _blend({pos: 1}, yes, no, ctx)
    if not u:
        k, rem = divmod(-w, v)
        if rem:
            return _form(no, ctx)
        cuts = ((k, -1), (k + 1, 1))
    else:
        # Compare (2*u*t + v)**2 to the discriminant. Strictness
        # decreases the integer bound by one, also at a repeated root.
        delta = v*v - 4*u*w - strict
        if delta < 0:
            return _form(no, ctx)
        root = isqrt(delta)
        twice = 2*u
        if equality:
            if root*root != delta:
                return _form(no, ctx)
            cuts = []
            for numerator in (-v - root, -v + root):
                k, rem = divmod(numerator, twice)
                if not rem:
                    cuts.extend(((k, -1), (k + 1, 1)))
                if not root:
                    break
        else:
            lo = -((v + root) // twice)
            hi = (root - v) // twice + 1
            cuts = ((lo, -1), (hi, 1))

    # Project each prefix t < k into x coordinates. Skipped y levels
    # can give equal cuts, whose contributions must cancel exactly.
    mask = {}
    for k, sign in cuts:
        if a:
            k = (k*d - b + a - 1) // a
        if k > 0:
            pos = min(k << 4, end)
            weight = mask.get(pos, 0) + sign
            if weight:
                mask[pos] = weight
            else:
                del mask[pos]
    if not mask:
        return _form(no, ctx)
    if len(mask) == 1 and end in mask:
        return _form(yes, ctx)

    # no + mask * (yes - no). Each arm is translated just once.
    if type(yes) is int and type(no) is int:
        for k in mask:
            mask[k] *= yes - no
        if no:
            mask[end] = mask.get(end, 0) + no
        return mask
    return _blend(mask, yes, no, ctx)


def _blend(mask, yes, no, ctx):
    left = _form(yes, ctx)
    right = _form(no, ctx)
    if not right:
        return _product(mask, left)
    return _add(right, _product(mask, _add(left, right, -1)))


def _form(node, ctx):
    end = ctx[0]
    if type(node) is int:
        return {end: node} if node else {}
    if node == "x":
        return {end + 1: 1}
    if node == "y":
        return {end + 4: 1} if ctx[1] else {end: ctx[2] // ctx[3]}
    op = node[0]
    if op == "if":
        return _branch(node, ctx)
    _, p, q = node
    if op == "*":
        if type(p) is int:
            p, q = q, p
        if type(q) is int:
            return {k: v*q for k, v in _form(p, ctx).items()} if q else {}
        return _product(_form(p, ctx), _form(q, ctx))
    return _add(_form(p, ctx), _form(q, ctx), 1 if op == "+" else -1)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if expr == "y":
        return total(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    if n <= 3:
        answer = 0
        for x in range(n):
            answer += _point(expr, x, (a*x + b) // d)
        return answer

    if (a*(n-1) + b) // d == b // d:
        a = 0
    terms = _form(expr, (n << 4, a, b, d))
    answer = 0
    rounded = {}
    for key, value in terms.items():
        if not value:
            continue
        k, code = key >> 4, key & 15
        if code == 0:
            answer += value*k
        elif code == 1:
            answer += value * (k*(k-1)//2)
        elif code == 2:
            answer += value * (k*(k-1)*(2*k-1)//6)
        elif code == 3:
            answer += value * (k*(k-1)//2)**2
        else:
            # Combine all rounded terms into one callback per endpoint.
            weights = rounded.get(k)
            if weights is None:
                weights = rounded[k] = [0] * 10
            weights[_INDEX[code]] = value
    for k, weights in rounded.items():
        answer += total(k, a, b, d, tuple(weights))
    return answer
