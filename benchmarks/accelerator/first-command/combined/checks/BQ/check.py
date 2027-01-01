"""Independent checks for berth quotes and trailer deliveries."""


def _shape(node):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if node == "x":
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("<=", ">")
        assert all(type(q) is int and abs(q) <= 10**15 for q in node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "*")
    i, h, d = _shape(node[-2])
    j, k, f = _shape(node[-1])
    return i + j + 1, 1 + max(h, k), d + f if node[0] == "*" else max(d, f)


def _point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        q = (a * x + b) * x + c
        take = q <= 0 if op == "<=" else q > 0
        return _point(yes if take else no, x)
    a, b = _point(node[1], x), _point(node[2], x)
    return a + b if node[0] == "+" else a * b


def check(app, specialist):
    berths, trips = specialist.solve_curve, specialist.solve_rounded
    for seed in (31, 32, 34, 35, 36, 500147):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 500, 2999):
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            m, a, b, d, c = rounded
            assert type(curve) is type(rounded) is type(c) is tuple
            assert len(curve) == 2 and type(curve[0]) is int and curve[0] == m == n
            _, rent, window = curve[1]
            reduced, normal = window[-2:]
            assert 1500 <= rent <= 3500 and 1 <= reduced[3] == normal[3] <= 3
            assert -12 <= normal[4] <= -5 and 3 <= reduced[4] - normal[4] <= 7
            size, depth, degree = _shape(curve[1])
            assert size <= 40 and depth <= 12 and degree <= 5
            assert all(type(v) is int for v in (m, a, b, d, *c))
            assert d in (5, 6, 8, 10) and 1 <= a <= 3 and 4 <= b - d + 1 <= 13
            assert len(c) == 10 and max(map(abs, c)) <= 10**6 and c[2] and c[4]
            assert c[4] % 2 == 0 and not any((c[3], *c[5:]))
            p, q = berths(curve), trips(rounded)
            assert type(p) is int and p == app.curve_direct(seed, n), (seed, n, p)
            assert type(q) is int and q == app.rounded_direct(seed, n), (seed, n, q)

    # Repair ends after week 9. At dock 10 exactly four trailers are full.
    seed = 500147
    assert [berths(app.curve(seed, n)) for n in (9, 10, 11)] == [100200, 146960, 177020]
    assert [trips(app.rounded(seed, n)) for n in (10, 11, 12)] == [108671, 128651, 153775]

    n = 10**15
    x = n - 1
    _, tree = app.curve(seed, n)
    assert berths((n, tree)) - berths((x, tree)) == _point(tree, x)
    _, a, b, d, c = app.rounded(seed, n)
    y = (a * x + b) // d
    powers = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    expected = sum(v * w for v, w in zip(c, powers))
    assert trips((n, a, b, d, c)) - trips((x, a, b, d, c)) == expected
