"""Exact totals of piecewise integer polynomials on a half-open interval."""


def _arithmetic(op, p, q):
    # Coefficients are stored in increasing order of exponent.
    if op == "*":
        if len(p) > len(q):
            p, q = q, p
        if len(p) == 1:
            scale = p[0]
            if not scale:
                return (0,)
            if scale == 1:
                return q
            if len(q) == 1:
                return (scale * q[0],)
            return tuple(scale * x for x in q)
        if p == (0, 1):
            return (0,) + q
        if q == (0, 1):
            return (0,) + p
        if len(q) == 2:
            return (p[0] * q[0], p[0] * q[1] + p[1] * q[0], p[1] * q[1])
        out = [0] * (len(p) + len(q) - 1)
        for i, x in enumerate(p):
            if x:
                for j, y in enumerate(q):
                    out[i + j] += x * y
        return tuple(out)

    if len(q) == 1:
        k = q[0] if op == "+" else -q[0]
        return (p[0] + k,) + p[1:] if k else p
    if op == "-" and p == q:
        return (0,)
    out = list(p) + [0] * (len(q) - len(p))
    if op == "+":
        for i, x in enumerate(q):
            out[i] += x
    else:
        for i, x in enumerate(q):
            out[i] -= x
    while len(out) > 1 and not out[-1]:
        out.pop()
    return tuple(out)


def _combine(op, left, right, hi):
    # A tuple covers the entire interval. Only split results need a list.
    if type(left) is tuple:
        if type(right) is tuple:
            return _arithmetic(op, left, right)
        if (op == "+" and left == (0,)) or (op == "*" and left == (1,)):
            return right
        left = [(hi, left)]
    elif type(right) is tuple:
        if op == "*":
            if right == (0,):
                return right
            if right == (1,):
                return left
        elif right == (0,):
            return left
        right = [(hi, right)]

    i = j = 0
    out = []
    while True:
        a, p = left[i]
        b, q = right[j]
        end = a if a < b else b
        value = _arithmetic(op, p, q)
        if out and out[-1][1] == value:
            out[-1] = (end, value)
        else:
            out.append((end, value))
        if end == hi:
            return value if len(out) == 1 else out
        if a == end:
            i += 1
        if b == end:
            j += 1


def _append(out, node, lo, hi):
    piece = _pieces(node, lo, hi)
    if type(piece) is tuple:
        out.append((hi, piece))
    else:
        out.extend(piece)


def _pieces(node, lo, hi):
    if type(node) is int:
        return (node,)
    if type(node) is str:
        return (lo,) if hi == lo + 1 else (0, 1)
    if node[0] != "if":
        if node[0] == "-" and node[1] == node[2]:
            return (0,)
        if node[0] == "*" and node[2] == 0:
            return (0,)
        left = _pieces(node[1], lo, hi)
        if node[0] == "*" and left == (0,):
            return left
        right = _pieces(node[2], lo, hi)
        return _combine(node[0], left, right, hi)

    _, op, a, b, c, yes, no = node
    if yes == no:
        return _pieces(yes, lo, hi)
    equal = op == "==" or op == "!="
    strict = op == "<" or op == ">="
    if op[0] in ">!":
        yes, no = no, yes
    # Now test equality, strict negativity or nonpositivity.
    if hi == lo + 1:
        c = (a * lo + b) * lo + c
        a = b = 0
    if not a and not b:
        match = c == 0 if equal else c <= -strict
        return _pieces(yes if match else no, lo, hi)
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            yes, no = no, yes
            strict = not strict

    if not a:
        if not equal:
            cut = (-c - strict) // b + 1
            if cut <= lo:
                return _pieces(no, lo, hi)
            if cut >= hi:
                return _pieces(yes, lo, hi)
            out = []
            _append(out, yes, lo, cut)
            _append(out, no, cut, hi)
            return out
        root, residue = divmod(-c, b)
        if residue or root < lo or root >= hi:
            return _pieces(no, lo, hi)
        bands = ((root, root + 1),)
    else:
        # 4*a*P(x) = (2*a*x+b)**2 - D. Strictness removes one
        # from the largest permitted square before taking its floor root.
        disc = b * b - 4 * a * c - strict
        if disc < 0:
            return _pieces(no, lo, hi)
        scale = 2 * a
        # The linear coordinate ranges from u to v. Compare the farthest
        # endpoint and, on a single side of zero, the nearest endpoint.
        u, v = scale * lo + b, scale * (hi - 1) + b
        far = max(-u, v)
        # For equality, a corner on the boundary must still be inspected.
        if far * far <= disc - equal:
            return _pieces(no if equal else yes, lo, hi)
        if (u > 0 and u * u > disc) or (v < 0 and v * v > disc):
            return _pieces(no, lo, hi)
        if not disc:
            root, residue = divmod(-b, scale)
            if residue:
                return _pieces(no, lo, hi)
            bands = ((root, root + 1),)
        else:
            from math import isqrt
            radius = isqrt(disc)
            if equal:
                if radius * radius != disc:
                    return _pieces(no, lo, hi)
                bands = tuple(
                    (root, root + 1)
                    for num in (-b - radius, -b + radius)
                    for root, residue in (divmod(num, scale),)
                    if not residue
                )
            else:
                bands = ((-((b + radius) // scale), (radius - b) // scale + 1),)

    # Clip the selected bands to the caller's interval.
    pos = lo
    out = []
    for start, end in bands:
        if end <= pos or start >= hi or start >= end:
            continue
        if start > pos:
            _append(out, no, pos, start)
            pos = start
        if end >= hi:
            if pos == lo:
                return _pieces(yes, lo, hi)
            _append(out, yes, pos, hi)
            return out
        _append(out, yes, pos, end)
        pos = end
    if pos == lo:
        return _pieces(no, lo, hi)
    _append(out, no, pos, hi)
    return out


def _prefix(p, n):
    # Exact power sums over 0 <= x < n, factored through the triangular sum t.
    result = n * p[0]
    size = len(p)
    if size == 1 or n <= 1:
        return result
    t = n * (n - 1) // 2
    result += p[1] * t
    if size == 2:
        return result
    squares = t * (2 * n - 1) // 3
    result += p[2] * squares
    if size == 3:
        return result
    cubes = t * t
    result += p[3] * cubes
    if size > 4:
        result += p[4] * (squares * (6 * t - 1) // 5)
    if size > 5:
        result += p[5] * (cubes * (4 * t - 1) // 3)
    if size > 6:
        result += p[6] * (squares * (12 * cubes - 6 * t + 1) // 7)
    if size > 7:
        result += p[7] * (cubes * (6 * cubes - 4 * t + 1) // 3)
    if size > 8:
        result += p[8] * (squares * (40 * cubes * (t - 1) + 18 * t - 3) // 15)
    return result


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        return n * (n - 1) // 2
    pieces = _pieces(expr, 0, n)
    if type(pieces) is tuple:
        return _prefix(pieces, n)
    lo = total = 0
    for hi, p in pieces:
        if len(p) == 1:
            total += (hi - lo) * p[0]
        elif len(p) == 2:
            total += (hi - lo) * (2 * p[0] + (lo + hi - 1) * p[1]) // 2
        else:
            total += _prefix(p, hi) - _prefix(p, lo)
        lo = hi
    return total
