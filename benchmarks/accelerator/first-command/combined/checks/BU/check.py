"""Check passenger delays and bus recovery time at dispatch boundaries."""


def _point(expr, x):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, test, a, b, c, yes, no = expr
        assert test in ("<", "<=")
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        value = a*x*x + b*x + c
        take = value < 0 or (test == "<=" and value == 0)
        return _point(yes if take else no, x)
    op, left, right = expr
    assert op in ("+", "*")
    u, v = _point(left, x), _point(right, x)
    return u * v if op == "*" else u + v


def check(app, specialist):
    curve = specialist.solve_curve
    rounded = specialist.solve_rounded
    lengths = (*range(16), 27, 28, 29, 270, 271, 272, 500, 637, 638, 639, 2997)
    for seed in (40121, 40133, 61057, 91357, 131071, 173711):
        for n in lengths:
            cd = app.curve(seed, n)
            rd = app.rounded(seed, n)
            assert cd[0] == rd[0] == n
            _, a, b, d, c = rd
            assert all(type(v) is int for v in (n, a, b, d, *c))
            assert 0 < a < d < b <= 10**15
            assert c == (0, 0, d-b-1, 0, -a, d, 0, 0, 0, 0)
            assert max(map(abs, c)) <= 10**6
            got = curve(cd)
            assert type(got) is int and got == app.curve_direct(seed, n), (seed, n, got)
            if n == 15:
                assert got == sum(_point(cd[1], x) for x in range(n))
            got = rounded(rd)
            assert type(got) is int and got == app.rounded_direct(seed, n), (seed, n, got)

    # A marshal changes the delay at trip 2. Peak riders last through trip 6.
    seed = 40133
    assert [curve(app.curve(seed, n)) for n in (2, 3, 7, 8)] == [2296, 2756, 4596, 4776]
    # The circuit fits 23 headways exactly at scenario 270.
    totals = [rounded(app.rounded(seed, n)) for n in range(269, 273)]
    assert [v-u for u, v in zip(totals, totals[1:])] == [667, 0, 12264]

    n = 10**15
    x = n - 1
    _, expr = app.curve(seed, n)
    assert curve((n, expr)) - curve((x, expr)) == _point(expr, x)
    _, a, b, d, c = app.rounded(seed, n)
    duration = -c[2] + a*x
    wait = (-duration) % d
    fleet = (duration + wait) // d
    assert rounded((n, a, b, d, c)) - rounded((x, a, b, d, c)) == fleet * wait
