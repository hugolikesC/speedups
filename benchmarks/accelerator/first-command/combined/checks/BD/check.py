"""Museum queue and workshop totals checked against separate invariants."""


def _minute(expr, x):
    if expr == "x":
        return x
    if type(expr) is int:
        return expr
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        v = a * x * x + b * x + c
        assert op in ("<", ">")
        select = v < 0 if op == "<" else v > 0
        return _minute(yes if select else no, x)
    op, left, right = expr
    u, v = _minute(left, x), _minute(right, x)
    assert op in ("+", "-", "*")
    return u + v if op == "+" else u - v if op == "-" else u * v


def _workshop_total(app, seed, n, limit):
    # Advancing by limit sessions increases both staff and duration linearly.
    # Each block costs a quadratic in its index, so its cumulative sum is cubic.
    q, r = divmod(n, limit)
    a, b, c, d = (app.rounded_direct(seed, r + j * limit) for j in range(4))
    second = c - 2 * b + a
    third = d - 3 * c + 3 * b - a
    return (a + q * (b - a) + q * (q - 1) // 2 * second
            + q * (q - 1) * (q - 2) // 6 * third)


def check(app, specialist):
    n = 10**15
    for seed in (742619, 3154077, 962873, 8415991, 9576283, 6342781):
        length, rule = app.curve(seed, n)
        join = -rule[4]
        assert length == n and 2 <= join <= 12 and -9 <= rule[6][3] <= -2
        assert 3 <= _minute(rule, 0) <= 18
        assert 1 <= _minute(rule, 1) - _minute(rule, 0) <= 5
        assert _minute(rule, join + 1) == max(0, _minute(rule, join) + rule[6][3])
        # At most 78 waiting at minute 12 and at least two leave per minute.
        empty = next(x for x in range(join, 52) if _minute(rule, x) == 0)
        assert _minute(rule, empty - 1) > 0 and _minute(rule, empty + 1) == 0

        length, size, offset, limit, c = app.rounded(seed, n)
        assert all(type(v) is int for v in (length, size, offset, limit))
        teams, rem = divmod(offset + 1 - limit, size)
        assert length == n and not rem and 2 <= teams <= 6
        assert 2 <= size <= 5 and 8 <= limit <= 16
        assert len(c) == 10 and all(type(v) is int and abs(v) <= 10**6 for v in c)
        assert 2 <= c[4] <= 5 and 20 <= c[2] - teams * c[4] <= 35
        assert c == (0, 0, c[2], 0, c[4], 0, 0, 0, 0, 0)
        fit = next(x for x in range(limit) if (teams + x) * size % limit == 0)
        sizes = {0, 1, join, join + 1, join + 2, empty - 1, empty, empty + 1,
                 fit, fit + 1, fit + 2, 500, 2999}
        for k in sorted(sizes):
            queue = app.curve(seed, k)
            lab = app.rounded(seed, k)
            assert queue == (k, rule) and lab == (k, size, offset, limit, c)
            a = specialist.solve_curve(queue)
            b = specialist.solve_rounded(lab)
            assert type(a) is int and a == app.curve_direct(seed, k), (seed, k, "queue")
            assert type(b) is int and b == app.rounded_direct(seed, k), (seed, k, "lab")

        x = n - 1
        total = specialist.solve_curve((n, rule))
        assert type(total) is int and total == app.curve_direct(seed, empty)
        prior = specialist.solve_curve((x, rule))
        assert type(prior) is int and total - prior == _minute(rule, x)

        params = size, offset, limit, c
        total = specialist.solve_rounded((n, *params))
        assert type(total) is int and total == _workshop_total(app, seed, n, limit)
        prior = specialist.solve_rounded((x, *params))
        pupils = (teams + x) * size
        staff = -(-pupils // limit)
        assert type(prior) is int and total - prior == staff * (c[2] + c[4] * x)
