"""Check rink costs against daily billing, gate waits and single-item changes."""


def _point(t, x):
    if type(t) is int:
        assert abs(t) <= 10**6
        return t, 1, 1, 0
    if t == "x":
        assert type(t) is str
        return x, 1, 1, 1
    assert type(t) is tuple
    u, m, l, p = _point(t[-2], x)
    v, k, r, q = _point(t[-1], x)
    if t[0] == "if":
        _, op, a, b, c, _, _ = t
        assert op == ">" and all(type(i) is int and abs(i) <= 10**15 for i in (a, b, c))
        value = u if a*x*x + b*x + c > 0 else v
    else:
        assert len(t) == 3
        value = {"+": u+v, "-": u-v, "*": u*v}[t[0]]
    return value, 1+m+k, 1+max(l, r), p+q if t[0] == "*" else max(p, q)


def _weight(data, x):
    _, a, b, d, c = data
    assert type(c) is tuple and len(c) == 10 and max(map(abs, c)) <= 10**6
    assert all(type(i) is int for i in (a, b, d, *c))
    assert max(abs(a), abs(b)) <= 10**15 and 1 <= d <= 10**15 and a % d
    assert c[4] < 0 and c[5] > 0
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k * t for k, t in zip(c, terms))


def check(app, specialist):
    lengths = (0, 1, 2, 6, 9, 10, 12, 13, 15, 16, 89, 90, 91, 147, 148,
               149, 179, 180, 181, 500, 2999)
    seeds = (950231, 950241, 950242, 950246, 950247, 950248, 950249)
    assert sum(lengths) * len(seeds) < 120000
    for seed in seeds:
        for n in lengths:
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            for job in (curve, rounded):
                assert type(job) is tuple and type(job[0]) is int and job[0] == n
            _, count, depth, degree = _point(curve[1], 0)
            assert count <= 40 and depth <= 12 and degree <= 5
            _weight(rounded, 0)
            cost = specialist.solve_curve(curve)
            wait = specialist.solve_rounded(rounded)
            assert type(cost) is int and cost == app.curve_direct(seed, n), (seed, n)
            assert type(wait) is int and wait == app.rounded_direct(seed, n), (seed, n)

    # Exact stock on days 1 and 9 charges holding only. Arrival 147
    # is on the opening, with very different waits to either side.
    seed = 950242
    for day in (1, 9):
        _, tree = app.curve(seed, day + 1)
        assert _point(tree, day)[0] == tree[1] == 890
    gate = app.rounded(seed, 149)
    assert [_weight(gate, x) for x in (146, 147, 148)] == [49, 0, 29929]

    n = 10**15
    curve = app.curve(seed, n)
    rounded = app.rounded(seed, n)
    for data, solve, expected in (
        (curve, specialist.solve_curve, _point(curve[1], n-1)[0]),
        (rounded, specialist.solve_rounded, _weight(rounded, n-1)),
    ):
        value = solve(data)
        previous = solve((n-1, *data[1:]))
        assert type(value) is int and type(previous) is int and value - previous == expected
