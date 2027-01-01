"""Flower market checks using individual wages and stall visits."""


def _wage(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, test, a, b, c, yes, no = expr
        assert test == ">" and a < 0
        return _wage(yes if a*x*x + b*x + c > 0 else no, x)
    op, left, right = expr
    p, q = _wage(left, x), _wage(right, x)
    if op == "+":
        return p + q
    if op == "-":
        return p - q
    assert op == "*"
    return p * q


def _visit(x, a, b, d, c):
    y = (a*x + b) // d
    return c[0] + c[1]*x + c[2]*y + c[4]*x*y


def _aisle_total(n, a, b, d, c):
    # At fixed x mod d, trips grow linearly. Visit cost is quadratic.
    total = 0
    for r in range(d):
        count = (n + d - 1 - r) // d
        p, q, z = (_visit(r + j*d, a, b, d, c) for j in range(3))
        pairs = count * (count - 1) // 2
        triples = pairs * (count - 2) // 3
        total += count*p + pairs*(q-p) + triples*(z-2*q+p)
    return total


def check(app, specialist):
    for seed in (473016, 473017, 473024, 473027, 473040, 473056):
        for n in (*range(24), 500, 2999):
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            assert curve[0] == rounded[0] == n
            _, a, b, d, c = rounded
            assert 1 <= a <= 3 and 5 <= d <= 9 and 4 <= b-d+1 <= 12
            assert len(c) == 10 and c[3] == 0 and c[5:] == (0,)*5
            wages = specialist.solve_curve(curve)
            water = specialist.solve_rounded(rounded)
            assert type(wages) is int and wages == app.curve_direct(seed, n), (seed, n, 'curve')
            assert type(water) is int and water == app.rounded_direct(seed, n), (seed, n, 'rounded')

    seed, n = 473016, 10**15
    _, expr = app.curve(seed, n)
    _, a, b, d, c = app.rounded(seed, n)
    wages = specialist.solve_curve((n, expr))
    water = specialist.solve_rounded((n, a, b, d, c))
    prev_wages = specialist.solve_curve((n-1, expr))
    prev_water = specialist.solve_rounded((n-1, a, b, d, c))
    assert all(type(x) is int for x in (wages, water, prev_wages, prev_water))
    assert wages - prev_wages == _wage(expr, n-1)
    assert water - prev_water == _visit(n-1, a, b, d, c)
    # Day <= 9 and radius <= 6. Day 15 and later are ordinary days.
    assert wages == sum(_wage(expr, i) for i in range(15)) + (n-15)*_wage(expr, 15)
    assert water == _aisle_total(n, a, b, d, c)
