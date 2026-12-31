"""Sum conditional integer polynomials by merging runs of coefficients."""

from math import isqrt


def _combine(op, u, v):
    """Coefficient order starts at the constant term."""
    if op == "*":
        if len(u) > len(v):
            u, v = v, u
        if len(u) == 1:
            scale = u[0]
            if not scale:
                return (0,)
            if scale == 1:
                return v
            return tuple(scale * y for y in v)
        if u == (0, 1):
            return (0,) + v
        result = [0] * (len(u) + len(v) - 1)
        for i, x in enumerate(u):
            if x:
                for j, y in enumerate(v):
                    result[i+j] += x*y
        return tuple(result)
    result = list(u)
    if len(v) > len(u):
        result.extend([0] * (len(v) - len(u)))
    if op == "+":
        for i, y in enumerate(v):
            result[i] += y
    else:
        for i, y in enumerate(v):
            result[i] -= y
    while len(result) > 1 and not result[-1]:
        result.pop()
    return tuple(result)


def _merge(op, left, right, stop):
    # A tuple is a single polynomial. Only changing subtrees need lists
    # of (exclusive end, polynomial) pairs.
    if type(left) is tuple:
        if type(right) is tuple:
            return _combine(op, left, right)
        left = ((stop, left),)
    elif type(right) is tuple:
        right = ((stop, right),)
    result = []
    i = j = 0
    while True:
        a, u = left[i]
        b, v = right[j]
        end = a if a < b else b
        poly = _combine(op, u, v)
        if result and result[-1][1] == poly:
            result[-1] = (end, poly)
        else:
            result.append((end, poly))
        if end == stop:
            return result[0][1] if len(result) == 1 else result
        if end == a:
            i += 1
        if end == b:
            j += 1


def _append(parts, child, lo, hi):
    block = _build(child, lo, hi)
    if type(block) is tuple:
        parts.append((hi, block))
    else:
        parts.extend(block)


def _build(expr, lo, hi):
    if type(expr) is int:
        return (expr,)
    if expr == "x":
        return (0, 1)
    if expr[0] != "if":
        op, left, right = expr
        u = _build(left, lo, hi)
        if op == "*" and u == (0,):
            return u
        return _merge(op, u, _build(right, lo, hi), hi)

    _, op, a, b, c, yes, no = expr
    # Retain equality or a nonpositive test. For integers P < 0 is
    # equivalent to P + 1 <= 0. Complement by exchanging the children.
    equal = op == "==" or op == "!="
    if op in (">", ">=", "!="):
        yes, no = no, yes
    if op in ("<", ">="):
        c += 1
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            c += 1
            yes, no = no, yes

    if a == 0:
        if b == 0:
            hit = c == 0 if equal else c <= 0
            return _build(yes if hit else no, lo, hi)
        if equal:
            root, rem = divmod(-c, b)
            if rem:
                return _build(no, lo, hi)
            start, stop = root, root + 1
        else:
            start, stop = lo, (-c)//b + 1
    else:
        # 4*a*P = (2*a*x + b)**2 - discriminant, with a positive.
        disc = b*b - 4*a*c
        if disc < 0:
            return _build(no, lo, hi)
        s = isqrt(disc)
        den = 2*a
        if equal:
            if s*s != disc:
                return _build(no, lo, hi)
            x, rx = divmod(-b-s, den)
            y, ry = divmod(-b+s, den)
            first = not rx and lo <= x < hi
            second = not ry and lo <= y < hi
            if first and second and y > x+1:
                parts = []
                if lo < x:
                    _append(parts, no, lo, x)
                _append(parts, yes, x, x+1)
                _append(parts, no, x+1, y)
                _append(parts, yes, y, y+1)
                if y+1 < hi:
                    _append(parts, no, y+1, hi)
                return parts
            if not (first or second):
                return _build(no, lo, hi)
            start = x if first else y
            stop = (y if second else x) + 1
        else:
            start = -((b+s)//den)
            stop = (s-b)//den + 1

    if start < lo:
        start = lo
    if stop > hi:
        stop = hi
    if start >= stop:
        return _build(no, lo, hi)
    if start == lo and stop == hi:
        return _build(yes, lo, hi)
    parts = []
    if start > lo:
        _append(parts, no, lo, start)
    _append(parts, yes, start, stop)
    if stop < hi:
        _append(parts, no, stop, hi)
    return parts


def _prefix(t, p):
    # S_k(t) = sum(x**k for x in range(t)). Each factorization below
    # vanishes at zero and has first difference t**k.
    result = p[0]*t
    if t < 2:
        return result
    u = t*(t-1)
    v = u*(2*t-1)
    result += p[1]*(u//2) + p[2]*(v//6)
    d = len(p) - 1
    if d >= 3:
        w = u*u
        result += p[3]*(w//4)
        if d >= 4:
            result += p[4]*(v*(3*u-1)//30)
        if d >= 5:
            result += p[5]*(w*(2*u-1)//12)
        if d >= 6:
            result += p[6]*(v*(3*w-3*u+1)//42)
        if d >= 7:
            result += p[7]*(w*(3*w-4*u+2)//24)
        if d >= 8:
            result += p[8]*(v*(5*u*w-10*w+9*u-3)//90)
    return result


def _span_sum(lo, hi, p):
    if len(p) == 1:
        return (hi-lo)*p[0]
    if len(p) == 2:
        return (hi-lo)*(2*p[0] + (lo+hi-1)*p[1])//2
    if hi == lo+1:
        value = 0
        for c in reversed(p):
            value = value*lo + c
        return value
    return _prefix(hi, p) - _prefix(lo, p)


def solve(n, expr):
    if n == 0:
        return 0
    parts = _build(expr, 0, n)
    if type(parts) is tuple:
        return _span_sum(0, n, parts)
    total = lo = 0
    for hi, poly in parts:
        total += _span_sum(lo, hi, poly)
        lo = hi
    return total
