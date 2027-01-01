"""Check locker wages and cage travel by summing individual generated terms."""


def _shape(t):
    if type(t) is int:
        assert abs(t) <= 10**6
        return 0, 1, 1
    if t == "x":
        return 1, 1, 1
    assert type(t) is tuple
    if t[0] == "if":
        assert len(t) == 7 and t[1] in ("<=", ">=")
        assert all(type(k) is int and abs(k) <= 10**15 for k in t[2:5])
    else:
        assert len(t) == 3 and t[0] in ("+", "*")
    a, h, u = _shape(t[-2])
    b, j, v = _shape(t[-1])
    return (a+b if t[0] == "*" else max(a, b)), 1+max(h, j), 1+u+v


def _visit(t, x):
    if type(t) is int:
        return t
    if t == "x":
        return x
    if t[0] == "if":
        _, op, a, b, c, yes, no = t
        value = (a*x+b)*x+c
        take = value <= 0 if op == "<=" else value >= 0
        return _visit(yes if take else no, x)
    l, r = _visit(t[1], x), _visit(t[2], x)
    return l+r if t[0] == "+" else l*r


def _wave(params, x):
    a, b, d, c = params
    y = (a*x+b)//d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k*v for k, v in zip(c, terms))


def check(app, specialist):
    for seed in (7919, 10301, 24617, 48079, 796231, 382917):
        tree = app.curve(seed, 0)[1]
        degree, depth, count = _shape(tree)
        assert tree[0] == "if" and tree[4] < 0
        assert degree <= 5 and depth <= 12 and count <= 40
        params = app.rounded(seed, 0)[1:]
        a, b, d, c = params
        assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, d))
        assert d > 0 and a % d
        assert type(c) is tuple and len(c) == 10 and c[5] != 0
        assert all(type(k) is int and abs(k) <= 10**6 for k in c)
        pay = travel = 0
        for n in range(3002):
            if n:
                pay += _visit(tree, n-1)
                travel += _wave(params, n-1)
            if n >= 32 and n not in (500, 3001):
                continue
            curve, rounded = app.curve(seed, n), app.rounded(seed, n)
            assert all(type(row) is tuple and type(row[0]) is int for row in (curve, rounded))
            assert curve == (n, tree) and rounded == (n, *params)
            wage = specialist.solve_curve(curve)
            walk = specialist.solve_rounded(rounded)
            assert type(wage) is int and type(walk) is int
            assert wage == pay == app.curve_direct(seed, n), (seed, n, "wage")
            assert walk == travel == app.rounded_direct(seed, n), (seed, n, "walk")

    n = 10**15
    for seed, make, solve, term in (
        (7919, app.curve, specialist.solve_curve, lambda p, x: _visit(p[0], x)),
        (382917, app.rounded, specialist.solve_rounded, _wave),
    ):
        before, after = make(seed, n-1), make(seed, n)
        assert all(type(row) is tuple and type(row[0]) is int for row in (before, after))
        assert make(seed, 0) == (0, *after[1:])
        assert before == (n-1, *after[1:]) and after[0] == n
        last, previous = solve(after), solve(before)
        assert type(last) is int and type(previous) is int
        assert last - previous == term(after[1:], n-1)
