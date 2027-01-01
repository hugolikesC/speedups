"""Check complete totals and the contribution of a single new tray or bay."""


def _pad(data):
    n, tree = data
    area = tree[1][1]
    _, _, a, b, c, yes, no = tree[2]
    cells = ("*", ("+", "x", 1), ("+", "x", 2))
    assert tree == ("*", ("*", area, cells), ("if", ">=", a, b, c, 2, 1))
    assert all(type(k) is int for k in (area, a, b, c, yes, no))
    assert 0 < area <= 10**6 and 0 < a <= 400 and b == 3 * a
    assert -12000 < c < 0 and 3500 <= 2 * a - c <= 12000
    if not n:
        return 0
    x = n - 1
    pads = yes if (a * x + b) * x + c >= 0 else no
    return pads * area * (x + 1) * (x + 2)


def _trip(data):
    n, a, b, d, c = data
    assert type(c) is tuple and len(c) == 10
    assert all(type(k) is int for k in (a, b, d, *c))
    assert 1 <= a <= 7 and d in (12, 16, 20, 24, 30, 36)
    assert 4 <= b - d + 1 <= 40
    assert c == (0, 0, c[2], 0, c[4], 0, 0, 0, 0, 0)
    assert 6 <= c[2] <= 30 and 4 <= c[4] <= 10
    assert c[2] % 2 == c[4] % 2 == 0
    if not n:
        return 0
    x = n - 1
    loads = (a * x + b) // d
    return loads * (c[2] + c[4] * x)


def check(app, specialist):
    jobs = (
        (app.curve, specialist.solve_curve, app.curve_direct, _pad),
        (app.rounded, specialist.solve_rounded, app.rounded_direct, _trip),
    )
    lengths = (0, 1, 2, 3, 4, 5, 6, 7, 8, 21, 22, 23, 24, 500, 2999, 3000)
    for generate, solve, direct, last in jobs:
        for seed in (7013, 7015, 7017, 7025, 7070, 7146, 7148, 7275):
            prior, total = -2, 0
            for n in lengths:
                data = generate(seed, n)
                assert type(data) is tuple and type(data[0]) is int and data[0] == n
                increment = last(data)
                actual = solve(data)
                assert type(actual) is int and actual == direct(seed, n), (seed, n)
                if n == prior + 1:
                    assert actual - total == increment, (seed, n)
                prior, total = n, actual

        # For dispatch this adds the first order beyond an exact trolley load.
        n = 10**15
        full = generate(7275, n)
        shorter = generate(7275, n - 1)
        assert type(full) is type(shorter) is tuple
        assert type(full[0]) is type(shorter[0]) is int
        assert full[0] == n and shorter == (n - 1,) + full[1:]
        before, after = solve(shorter), solve(full)
        assert type(before) is type(after) is int
        assert after - before == last(full), (7275, n)
