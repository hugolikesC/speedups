"""Cross-check the orchestra plans at storage and cable boundaries."""


def _inspect(node, x):
    """Return the row charge, node count, depth and polynomial degree."""
    if type(node) is int:
        assert abs(node) <= 10**6
        return node, 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return x, 1, 1, 1
    assert type(node) is tuple
    op = node[0]
    left, ln, ld, lp = _inspect(node[-2], x)
    right, rn, rd, rp = _inspect(node[-1], x)
    if op == "if":
        assert len(node) == 7 and node[1] in ("<=", ">=")
        a, b, c = node[2:5]
        assert all(type(i) is int and abs(i) <= 10**15 for i in (a, b, c))
        t = a*x*x + b*x + c
        take = t <= 0 if node[1] == "<=" else t >= 0
        value = left if take else right
    else:
        assert len(node) == 3 and op in ("+", "-", "*")
        value = {"+": left+right, "-": left-right, "*": left*right}[op]
    degree = lp + rp if op == "*" else max(lp, rp)
    return value, ln + rn + 1, max(ld, rd) + 1, degree


def _row(item):
    n, a, b, d, c = item
    assert type(c) is tuple and len(c) == 10
    assert all(type(v) is int for v in (n, a, b, d, *c))
    assert 0 <= n <= 10**15 and max(abs(a), abs(b)) <= 10**15
    assert 1 <= d <= 10**15 and a % d and max(map(abs, c)) <= 10**6
    assert c[2] > 0 and c[4] > 0 and sum(v != 0 for v in c) == 2
    if not n:
        return 0
    x = n - 1
    y = (a*x + b) // d
    return y * (c[2] + c[4]*x)


def check(app, specialist):
    # Cover exact fits, partial rows, and all four cable capacities.
    for seed in (876331, 876333, 876335, 876339, 876341, 876343):
        previous_seconds = previous_length = 0
        for n in (*range(21), 500, 2999):
            curve, rounded = app.curve(seed, n), app.rounded(seed, n)
            assert type(curve) is tuple and type(rounded) is tuple
            assert type(curve[0]) is int and curve[0] == rounded[0] == n
            seconds = specialist.solve_curve(curve)
            length = specialist.solve_rounded(rounded)
            assert type(seconds) is int and seconds == app.curve_direct(seed, n)
            assert type(length) is int and length == app.rounded_direct(seed, n)
            row, count, depth, degree = _inspect(curve[1], max(0, n-1))
            wire = _row(rounded)
            assert count <= 40 and depth <= 12 and degree <= 5
            if 1 <= n <= 20:
                assert seconds - previous_seconds == row
                assert length - previous_length == wire
            previous_seconds, previous_length = seconds, length

    n = 10**15
    curve, rounded = app.curve(876331, n), app.rounded(876339, n)
    assert type(curve[0]) is int and curve[0] == rounded[0] == n
    row, count, depth, degree = _inspect(curve[1], n-1)
    assert count <= 40 and depth <= 12 and degree <= 5
    for solve, data, increment in (
        (specialist.solve_curve, curve, row),
        (specialist.solve_rounded, rounded, _row(rounded)),
    ):
        total = solve(data)
        prior = solve((n-1, *data[1:]))
        assert type(total) is type(prior) is int and total - prior == increment
