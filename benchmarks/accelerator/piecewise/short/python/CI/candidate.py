"""Exact totals for validated expressions on at most sixteen indices."""


def _point(node, x):
    while type(node) is tuple:
        op = node[0]
        if op != "if":
            u = _point(node[1], x)
            v = _point(node[2], x)
            return u * v if op == "*" else u + v if op == "+" else u - v
        _, test, a, b, c, yes, no = node
        value = (a * x + b) * x + c if x else c
        if value < 0:
            match = test in ("<", "<=", "!=")
        elif value > 0:
            match = test in (">", ">=", "!=")
        else:
            match = test in ("<=", ">=", "==")
        node = yes if match else no
    return x if node == "x" else node


def _branch(node, xs, total, factor=None):
    _, test, a, b, c, yes, no = node
    # Push a product past a zero arm without copying its other operand.
    if factor is not None:
        if yes != 0:
            yes = ("*", yes, factor)
        elif no != 0:
            no = ("*", no, factor)
    # Reduce all six integer predicates to equality or an inclusive bound.
    if test in (">", ">=", "!="):
        yes, no = no, yes
    equal = test in ("==", "!=")
    bound = -c - (test in ("<", ">="))
    if not a and not b:
        match = bound == 0 if equal else bound >= 0
        return _run(yes if match else no, xs, total)

    if total and type(no) is int:
        if equal:
            active = [x for x in xs if (a*x + b)*x == bound]
        else:
            active = [x for x in xs if (a*x + b)*x <= bound]
        if type(yes) is int:
            return no * len(xs) + (yes - no) * len(active)
        return no * (len(xs) - len(active)) + _run(yes, active, True)
    if total and type(yes) is int:
        if equal:
            active = [x for x in xs if (a*x + b)*x != bound]
        else:
            active = [x for x in xs if (a*x + b)*x > bound]
        return yes * (len(xs) - len(active)) + _run(no, active, True)

    if type(yes) is int and type(no) is int:
        if equal:
            return [yes if (a*x + b)*x == bound else no for x in xs]
        return [yes if (a*x + b)*x <= bound else no for x in xs]

    if equal:
        hits = [(a*x + b)*x == bound for x in xs]
    else:
        hits = [(a*x + b)*x <= bound for x in xs]
    if all(hits):
        return _run(yes, xs, total)
    if not any(hits):
        return _run(no, xs, total)

    # A product needs aligned values. Fill literal slots without visiting
    # their indices in the other child.
    if type(no) is int:
        left = [x for x, hit in zip(xs, hits) if hit]
        values = iter(_run(yes, left, False))
        return [next(values) if hit else no for hit in hits]
    if type(yes) is int:
        right = [x for x, hit in zip(xs, hits) if not hit]
        values = iter(_run(no, right, False))
        return [yes if hit else next(values) for hit in hits]

    left, right = [], []
    for x, hit in zip(xs, hits):
        (left if hit else right).append(x)
    if total:
        return _run(yes, left, True) + _run(no, right, True)
    u, v = iter(_run(yes, left, False)), iter(_run(no, right, False))
    return [next(u) if hit else next(v) for hit in hits]


def _run(node, xs, total):
    size = len(xs)
    if not size:
        return 0 if total else ()
    if type(node) is int:
        return node * size if total else [node] * size
    if node == "x":
        return sum(xs) if total else xs
    if size == 1:
        value = _point(node, xs[0])
        return value if total else (value,)
    op = node[0]
    if op == "if":
        return _branch(node, xs, total)
    _, left, right = node
    if total:
        if op == "+":
            return _run(left, xs, True) + _run(right, xs, True)
        if op == "-":
            return _run(left, xs, True) - _run(right, xs, True)
        if type(left) is int:
            return left * _run(right, xs, True) if left else 0
        if type(right) is int:
            return right * _run(left, xs, True) if right else 0
        if left[0] == "if" and (left[-2] == 0 or left[-1] == 0):
            return _branch(left, xs, True, right)
        if right[0] == "if" and (right[-2] == 0 or right[-1] == 0):
            return _branch(right, xs, True, left)
    pairs = zip(_run(left, xs, False), _run(right, xs, False))
    if op == "*":
        values = [u*v for u, v in pairs]
        return sum(values) if total else values
    if op == "+":
        return [u+v for u, v in pairs]
    return [u-v for u, v in pairs]


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n == 1:
        return _point(expr, 0)
    if n == 2:
        return _point(expr, 0) + _point(expr, 1)
    return _run(expr, range(n), True)
