"""Evaluate a short integer sum by passing columns through the tree."""


def _column(node, xs):
    # xs is the reusable range of indices or the scalar 0 for one index.
    if type(node) is int:
        return node
    if type(node) is str:
        return xs
    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        # Reduce six integer tests to equality and nonpositivity.
        if test in (">", ">=", "!="):
            yes, no = no, yes
        if test in ("<", ">="):
            c += 1
        equal = test in ("==", "!=")
        if not xs or a == b == 0:
            hit = c == 0 if equal else c <= 0
            return _column(yes if hit else no, xs)
        if type(yes) is int and type(no) is int:
            if equal:
                return [yes if (a*x + b)*x + c == 0 else no for x in xs]
            return [yes if (a*x + b)*x + c <= 0 else no for x in xs]

        if equal:
            mask = [(a*x + b)*x + c == 0 for x in xs]
        else:
            mask = [(a*x + b)*x + c <= 0 for x in xs]
        if all(mask):
            return _column(yes, xs)
        if not any(mask):
            return _column(no, xs)
        y = _column(yes, xs)
        z = _column(no, xs)
        if type(y) is int:
            y = (y,) * len(xs)
        if type(z) is int:
            z = (z,) * len(xs)
        return [p if bit else q for bit, p, q in zip(mask, y, z)]

    left = _column(node[1], xs)
    if op == "*" and left == 0:
        return 0
    right = _column(node[2], xs)
    if type(left) is int:
        if type(right) is int:
            return left * right if op == "*" else left + right if op == "+" else left - right
        left = (left,) * len(xs)
    elif type(right) is int:
        right = (right,) * len(xs)
    combine = int.__mul__ if op == "*" else int.__add__ if op == "+" else int.__sub__
    return map(combine, left, right)


def solve(n, expr):
    if n == 0:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        return n * (n - 1) // 2
    if n == 1:
        return _column(expr, 0)
    values = _column(expr, range(n))
    return n * values if type(values) is int else sum(values)
