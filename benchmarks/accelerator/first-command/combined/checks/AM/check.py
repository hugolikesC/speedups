"""Check prefix totals and marginal costs for ticket and shuttle planning."""


def _charge(tree, x):
    if tree == "x":
        return x
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return tree
    if tree[0] == "if":
        _, comparison, a, b, c, yes, no = tree
        assert comparison == ">"
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        return _charge(yes if (a*x + b)*x + c > 0 else no, x)
    op, left, right = tree
    lval = _charge(left, x)
    rval = _charge(right, x)
    if op == "+":
        return lval + rval
    if op == "-":
        return lval - rval
    assert op == "*"
    return lval * rval


def check(app, specialist):
    for seed in (3761, 3766, 3804, 3918, 3949):
        _, rule = app.curve(seed, 0)
        _, a, b, seats, c = app.rounded(seed, 0)
        assert all(type(v) is int for v in (a, b, seats))
        assert 1 <= a <= 6 and 11 <= b <= 47 and 12 <= seats <= 28
        assert type(c) is tuple and len(c) == 10
        assert all(type(v) is int and abs(v) <= 10**6 for v in c)
        gap, remainder = divmod(c[4], a)
        assert not remainder and gap in (4, 6, 8, 10, 12)
        previous = (0, 0)
        for n in (*range(33), 500, 2999, 3001):
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            assert curve == (n, rule) and rounded == (n, a, b, seats, c)
            desk = specialist.solve_curve(curve)
            wait = specialist.solve_rounded(rounded)
            assert type(desk) is int and desk == app.curve_direct(seed, n), (seed, n, desk)
            assert type(wait) is int and wait == app.rounded_direct(seed, n), (seed, n, wait)
            if 1 <= n <= 32:
                x = n - 1
                assert desk - previous[0] == _charge(rule, x), (seed, n)
                # Assign each rider to a shuttle by their place in the queue.
                added = sum(gap * (i // seats) for i in range(a*x + b))
                assert wait - previous[1] == added, (seed, n)
            previous = desk, wait

    # This slope visits only odd remainders. The final period lacks one train.
    n = 10**15
    x = n - 1
    _, rule = app.curve(3761, n)
    _, a, b, d, c = app.rounded(3761, n)
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    weight = sum(k * term for k, term in zip(c, terms))
    desk = specialist.solve_curve
    wait = specialist.solve_rounded
    assert desk((n, rule)) - desk((x, rule)) == _charge(rule, x)
    assert wait((n, a, b, d, c)) - wait((x, a, b, d, c)) == weight
