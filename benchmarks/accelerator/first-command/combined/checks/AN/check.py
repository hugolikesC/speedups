"""Cross-check rehearsal quotes and prop returns against individual plans."""


def _at(node, x, depth=1):
    """Evaluate both branches for the shape checks, returning value, degree and size."""
    assert depth <= 12
    if node == "x":
        return x, 1, 1
    if type(node) is int:
        assert abs(node) <= 10**6
        return node, 0, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert op in ("<", ">")
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        sign = (a*x + b)*x + c
        take_left = sign < 0 if op == "<" else sign > 0
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    lval, ld, ls = _at(left, x, depth + 1)
    rval, rd, rs = _at(right, x, depth + 1)
    if op == "*":
        return lval * rval, ld + rd, 1 + ls + rs
    if op == "+":
        value = lval + rval
    elif op == "-":
        value = lval - rval
    else:
        value = lval if take_left else rval
    return value, max(ld, rd), 1 + ls + rs


def _weight(params, x):
    a, b, d, c = params
    assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, d))
    assert d > 0 and a % d != 0 and type(c) is tuple and len(c) == 10
    assert all(type(v) is int and abs(v) <= 10**6 for v in c)
    assert c[2] and c[5]
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(coef * term for coef, term in zip(c, terms))


def check(app, specialist):
    lengths = (0, 1, 2, 3, 4, 5, 6, 7, 15, 16, 17, 26, 27, 28, 44, 45, 46, 500, 2999)
    for seed in (73291, 73547, 73613, 73847, 73939, 74017, 74621, 74923):
        expr = app.curve(seed, 0)[1]
        params = app.rounded(seed, 0)[1:]
        _, degree, size = _at(expr, 0)
        assert degree <= 5 and size <= 40
        _weight(params, 0)
        for n in lengths:
            curve, rounded = app.curve(seed, n), app.rounded(seed, n)
            assert curve == (n, expr) and rounded == (n, *params)
            wage = specialist.solve_curve(curve)
            seconds = specialist.solve_rounded(rounded)
            assert type(wage) is int and wage == app.curve_direct(seed, n), (seed, n, wage)
            assert type(seconds) is int and seconds == app.rounded_direct(seed, n), (seed, n, seconds)

    # Adding one plan must add just its literal cost, even at the largest length.
    n = 10**15
    for make, solve in ((app.curve, specialist.solve_curve),
                        (app.rounded, specialist.solve_rounded)):
        full, previous = make(73547, n), make(73547, n - 1)
        assert full[0] == n and previous == (n - 1, *full[1:])
        expected = _at(full[1], n - 1)[0] if len(full) == 2 else _weight(full[1:], n - 1)
        hi, lo = solve(full), solve(previous)
        assert type(hi) is type(lo) is int and hi - lo == expected, (hi, lo, expected)
