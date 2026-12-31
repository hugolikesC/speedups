"""Sum a valid cost tree over at most sixteen consecutive indices."""

from operator import add, mul, sub


def _visit(node, xs, total):
    # Return either the sum or a sequence aligned with the active indices.
    if type(node) is int:
        return node * len(xs) if total else [node] * len(xs)
    if node == "x":
        return sum(xs) if total else xs

    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        if yes == no:
            return _visit(yes, xs, total)
        below = test in ("<", "<=", "!=")
        equal = test in ("<=", "==", ">=")
        above = test in (">", ">=", "!=")
        if len(xs) == 1 or not (a or b):
            x = xs[0]
            v = (a*x + b)*x + c
            match = below if v < 0 else above if v else equal
            return _visit(yes if match else no, xs, total)
        if total and type(yes) is int and type(no) is int:
            # Only the number of matches matters for two fixed rates.
            count = 0
            for x in xs:
                v = (a*x + b)*x + c
                count += below if v < 0 else above if v else equal
            return count * yes + (len(xs) - count) * no
        take, skip = [], []
        neg = take if below else skip
        zero = take if equal else skip
        pos = take if above else skip
        for x in xs:
            v = (a*x + b)*x + c
            (neg if v < 0 else pos if v else zero).append(x)
        if not take:
            return _visit(no, xs, total)
        if not skip:
            return _visit(yes, xs, total)
        if total:
            return ((_visit(yes, take, True) if yes else 0)
                    + (_visit(no, skip, True) if no else 0))
        # Only a parent requiring individual values needs an ordered merge.
        y = iter(_visit(yes, take, False))
        z = iter(_visit(no, skip, False))
        return [next(y) if x in take else next(z) for x in xs]

    _, left, right = node
    if op != "*":
        if op == "-" and left == right:
            return 0 if total else [0] * len(xs)
        if not right:
            return _visit(left, xs, total)
        if not left and op == "+":
            return _visit(right, xs, total)
        combine = add if op == "+" else sub
        p = _visit(left, xs, total)
        q = _visit(right, xs, total)
        return combine(p, q) if total else list(map(combine, p, q))

    if type(right) is int:
        left, right = right, left
    if type(left) is int:
        if not left:
            return 0 if total else [0] * len(xs)
        if total:
            return left * _visit(right, xs, True)
        values = _visit(right, xs, False)
        return values if left == 1 else [left * v for v in values]

    if total and len(xs) == 1:
        if right == "x" and not xs[0]:
            return 0
        factor = _visit(left, xs, True)
        return factor * _visit(right, xs, True) if factor else 0

    # A conditional with a zero arm can prune even a large left operand.
    if right[0] == "if" and (not right[-2] or not right[-1]):
        left, right = right, left
    if left[0] == "if" and (not left[-2] or not left[-1]):
        yes, no = left[-2], left[-1]
        # Push the product into just one arm. Neither factor is duplicated.
        arms = (("*", yes, right) if yes else 0, ("*", no, right) if no else 0)
        return _visit(left[:5] + arms, xs, total)
    p = _visit(left, xs, False)
    if left == right:
        q = p
    elif right != "x" and 0 in p:
        active = [x for x, v in zip(xs, p) if v]
        if not active:
            return 0 if total else [0] * len(xs)
        q = _visit(right, active, False)
        if total:
            return sum(map(mul, filter(None, p), q))
        values = iter(q)
        return [v * next(values) if v else 0 for v in p]
    else:
        q = _visit(right, xs, False)
    values = map(mul, p, q)
    return sum(values) if total else list(values)


def solve(n, expr):
    return _visit(expr, range(n), True) if n else 0
