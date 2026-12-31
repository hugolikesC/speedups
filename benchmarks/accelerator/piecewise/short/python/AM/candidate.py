"""Exact totals over zero to sixteen consecutive integer points."""


def _point(node, x):
    while type(node) is tuple:
        op = node[0]
        if op == "if":
            _, test, a, b, c, yes, no = node
            v = (a * x + b) * x + c if x else c
            if v < 0:
                node = yes if test in ("<", "<=", "!=") else no
            elif v > 0:
                node = yes if test in (">", ">=", "!=") else no
            else:
                node = yes if test in ("==", "<=", ">=") else no
            continue
        _, left, right = node
        if type(left) is not int:
            left = x if type(left) is str else _point(left, x)
        if op == "*" and not left:
            return 0
        if type(right) is not int:
            right = x if type(right) is str else _point(right, x)
        return left + right if op == "+" else left - right if op == "-" else left * right
    return x if type(node) is str else node


def _total(node, lo, hi):
    if type(node) is int:
        return (hi - lo) * node
    if type(node) is str:
        return (hi - lo) * (lo + hi - 1) // 2
    if hi == lo + 1:
        return _point(node, lo)

    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        if yes is no:
            return _total(yes, lo, hi)
        neg = yes if test in ("<", "<=", "!=") else no
        pos = yes if test in (">", ">=", "!=") else no
        zero = yes if test in ("==", "<=", ">=") else no
        v = (a * lo + b) * lo + c if lo else c
        active = neg if v < 0 else pos if v else zero
        if not (a or b):
            return _total(active, lo, hi)
        # Q(x+1) - Q(x) advances by 2a. Close a run only on a branch change.
        step = a + a
        delta = a + b + step * lo
        if type(yes) is int and type(no) is int:
            result = active
            for _ in range(hi - lo - 1):
                v += delta
                delta += step
                result += neg if v < 0 else pos if v else zero
            return result
        result = 0
        for x in range(lo + 1, hi):
            v += delta
            delta += step
            selected = neg if v < 0 else pos if v else zero
            if selected is not active:
                result += _total(active, lo, x)
                lo, active = x, selected
        return result + _total(active, lo, hi)

    _, left, right = node
    if op == "+":
        return _total(left, lo, hi) + _total(right, lo, hi)
    if op == "-":
        return _total(left, lo, hi) - _total(right, lo, hi)
    if type(left) is int:
        return left * _total(right, lo, hi) if left else 0
    if type(right) is int:
        return right * _total(left, lo, hi) if right else 0
    result = 0
    for x in range(lo, hi):
        factor = _point(left, x)
        if factor:
            result += factor * _point(right, x)
    return result


def solve(n, expr):
    if not n:
        return 0
    if n == 1:
        return _point(expr, 0)
    return _total(expr, 0, n)
