"""Independent checks for bench repairs and picnic table deliveries."""


def _tree(node, x):
    """Return the value, node count, depth and degree at a fixed index."""
    if node == "x":
        return x, 1, 1, 1
    if type(node) is int:
        assert abs(node) <= 10**6
        return node, 1, 1, 0
    assert type(node) is tuple
    op = node[0]
    left, nl, dl, pl = _tree(node[-2], x)
    right, nr, dr, pr = _tree(node[-1], x)
    degree = max(pl, pr)
    if op == "if":
        _, test, a, b, c, _, _ = node
        assert test == ">" and a > 0 and b > 0 and c < 0
        assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, c))
        value = left if a*x*x + b*x + c > 0 else right
    else:
        assert len(node) == 3 and op in ("+", "-", "*")
        if op == "*":
            degree = pl + pr
            value = left * right
        else:
            value = left + right if op == "+" else left - right
    return value, 1 + nl + nr, 1 + max(dl, dr), degree


def _repair(data, x):
    _, tree = data
    value, nodes, depth, degree = _tree(tree, x)
    assert nodes <= 40 and depth <= 12 and degree <= 5
    assert tree[2][2][0] == "if"
    return value


def _delivery(data, x):
    _, a, b, d, c = data
    assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, d))
    assert 1 <= a <= 3 and 4 <= d <= 8 and 1 <= b-d+1 <= 15
    assert type(c) is tuple and len(c) == 10 and c[2] and c[4]
    assert all(type(k) is int and abs(k) <= 10**6 for k in c)
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k * term for k, term in zip(c, terms))


def check(app, specialist):
    for build, solve, direct, point in (
        (app.curve, specialist.solve_curve, app.curve_direct, _repair),
        (app.rounded, specialist.solve_rounded, app.rounded_direct, _delivery),
    ):
        for seed in (457, 462, 465, 484, 489):
            payload = build(seed, 0)[1:]
            last_n, previous = 0, 0
            for n in (0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 18, 500, 2999):
                data = build(seed, n)
                assert type(data) is tuple and type(data[0]) is int and data[0] == n
                assert data[1:] == payload
                got = solve(data)
                assert type(got) is int and got == direct(seed, n), (seed, n, got)
                if n == last_n + 1:
                    assert got - previous == point(data, n - 1), (seed, n)
                last_n, previous = n, got

        n = 10**15
        data = build(484, n)
        shorter = (n - 1, *data[1:])
        assert type(data) is tuple and type(data[0]) is int and data[0] == n
        assert shorter == build(484, n - 1) and data[1:] == build(484, 0)[1:]
        before, after = solve(shorter), solve(data)
        assert type(before) is type(after) is int
        assert after - before == point(data, n - 1)
