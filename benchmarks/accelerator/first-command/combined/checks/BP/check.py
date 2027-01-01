"""Check the photo desk's two totals using independent daily charges."""


def _day(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        assert op in ("<", "<=")
        value = (a * x + b) * x + c
        take = value < 0 or (value == 0 and op == "<=")
        return _day(yes if take else no, x)
    op, left, right = expr
    u, v = _day(left, x), _day(right, x)
    assert op in ("+", "-", "*")
    return u + v if op == "+" else u - v if op == "-" else u * v


def check(app, specialist):
    quote, archive = specialist.solve_curve, specialist.solve_rounded
    for seed in (43, 61, 127, 223, 744, 962, 973):
        _, expr = app.curve(seed, 0)
        op, rent, peak = expr
        assert op == "+" and rent[:4] == ("if", "<", 0, 1)
        assert 4 <= -rent[4] <= 10 and peak[:3] == ("if", "<=", 1)
        _, daily, (_, discount, _) = rent[5]
        assert daily in range(3600, 8501, 100) and discount in range(75, 201, 25)
        assert rent[6] == _day(rent[5], -rent[4])
        assert peak[5] in range(500, 1401, 100) and peak[6] == 0
        roots = [x for x in range(16) if x*x + peak[3]*x + peak[4] == 0]
        assert len(roots) == 2 and 1 <= roots[0] <= 6
        assert 3 <= roots[1] - roots[0] <= 9 and peak[3] < 0
        for x in range(17):
            change = quote((x + 1, expr)) - quote((x, expr))
            assert change == _day(expr, x), (seed, x, change)
            if x in roots:
                assert change - _day(rent, x) == peak[5]

        _, a, b, d, costs = app.rounded(seed, 0)
        first = b - d + 1
        assert d in (32768, 65536, 131072) and 1920 <= a <= 25920
        assert 0 <= first - a <= 4096 and first < d
        read, rem = divmod(costs[1], a)
        assert rem == 0 and 6 <= read <= 12 and read * first == costs[0]
        assert 1800 <= costs[2] <= 4600 and costs[3:] == (0,) * 7
        crossing = (d - first) // a + 2
        exact = {744: 187, 962: 178, 973: 240}.get(seed)
        around = () if exact is None else (exact - 1, exact, exact + 1)
        for n in (*range(18), crossing - 1, crossing, *around, 500, 2997):
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            assert curve == (n, expr) and rounded == (n, a, b, d, costs)
            assert quote(curve) == app.curve_direct(seed, n), ("curve", seed, n)
            assert archive(rounded) == app.rounded_direct(seed, n), ("archive", seed, n)
        if exact is not None:
            assert (first + (exact - 1) * a) % d == 0
            p, q, r = (archive(app.rounded(seed, n)) for n in around)
            assert (r - q) - (q - p) == read * a + costs[2]

    n = 10**15
    x = n - 1
    curve = app.curve(744, n)
    assert quote(curve) - quote((x, curve[1])) == _day(curve[1], x)
    rounded = app.rounded(973, n)
    _, a, b, d, costs = rounded
    occupied = b - d + 1 + a * x
    cards = -(-occupied // d)
    expected = costs[0] + costs[1] * x + costs[2] * cards
    assert archive(rounded) - archive((x,) + rounded[1:]) == expected
