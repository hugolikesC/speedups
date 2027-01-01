"""Independent endpoint checks for the press and packing calculations."""


def _panel(tree, x):
    # Inspect both arms, including any inactive branch at this index.
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return tree, 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return x, 1, 1, 1
    assert type(tree) is tuple
    op = tree[0]
    left, nl, dl, pl = _panel(tree[-2], x)
    right, nr, dr, pr = _panel(tree[-1], x)
    if op == "if":
        _, test, a, b, c, _, _ = tree
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        assert test in ("<", "<=")
        p = a*x*x + b*x + c
        value = left if p < 0 or (p == 0 and test == "<=") else right
    else:
        assert len(tree) == 3 and op in ("+", "-", "*")
        value = {"+": left+right, "-": left-right, "*": left*right}[op]
    degree = pl + pr if op == "*" else max(pl, pr)
    return value, nl + nr + 1, max(dl, dr) + 1, degree


def _last_curve(data):
    n, tree = data
    value, count, depth, degree = _panel(tree, n-1)
    assert count <= 40 and depth <= 12 and degree <= 5
    return value


def _last_rounded(data):
    n, a, b, d, c = data
    assert all(type(z) is int and abs(z) <= 10**15 for z in (a, b, d))
    assert 0 < a < d and type(c) is tuple and len(c) == 10
    assert all(type(z) is int and abs(z) <= 10**6 for z in c)
    assert c[0] < 0 and c[1] < 0 and c[2] > 0
    x = n - 1
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k*v for k, v in zip(c, terms))


def check(app, specialist):
    lengths = (0, 1, 5, 6, 7, 8, 9, 10, 11, 12, 20, 26, 27, 47, 48, 49, 500, 2999)
    jobs = (
        (app.curve, app.curve_direct, specialist.solve_curve, _last_curve, 741113, 10**15),
        (app.rounded, app.rounded_direct, specialist.solve_rounded, _last_rounded,
         741119, 10**15 - 15),
    )
    for make, direct, solve, last, big_seed, limit in jobs:
        for seed in (741113, 741119, 741127, 741131, 741143, 741149, 741163):
            for n in lengths:
                data = make(seed, n)
                assert type(data) is tuple and type(data[0]) is int and data[0] == n
                result = solve(data)
                assert type(result) is int and result == direct(seed, n), (seed, n)
                if n:
                    assert result - solve((n-1,) + data[1:]) == last(data), (seed, n)
        data = make(big_seed, limit)
        assert type(data) is tuple and type(data[0]) is int and data[0] == limit
        upper, lower = solve(data), solve((limit-1,) + data[1:])
        assert type(upper) is type(lower) is int and upper - lower == last(data)
