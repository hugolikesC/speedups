"""Check the festival estimates independently of the two shortcuts."""

from math import comb


def check(app, specialist):
    limit = 10**15
    lengths = (0, 1, 5, 6, 7, 8, 9, 12, 13, 16, 38, 48, 500, 2993)
    for seed in (835731, 835732, 835741, 835773, 835911):
        n, expr = app.curve(seed, limit)
        assert type(n) is int and n == limit
        op, branch, transport = expr
        assert all(type(t) is tuple for t in (expr, branch, transport))
        test, relation, aa, bb, cc, weighted, stake = branch
        mul, travel, variable = transport
        assert (op, test, relation, mul, variable) == ("+", "if", "<=", "*", "x")
        assert all(type(k) is int and abs(k) <= limit for k in (aa, bb, cc))
        assert all(type(k) is int and 0 < k <= 10**6 for k in (weighted, stake, travel))
        assert aa > 0 and weighted > stake

        def sign(x):
            inside = (aa*x + bb)*x + cc <= 0
            return travel*x + (weighted if inside else stake)

        n, a, b, d, c = app.rounded(seed, limit)
        assert type(n) is int and n == limit
        assert all(type(k) is int and 0 < k <= limit for k in (a, b, d))
        assert 0 < a < d <= 60 and b >= d
        assert type(c) is tuple and len(c) == 10
        assert all(type(k) is int and abs(k) <= 10**6 for k in c)
        assert c[0] < 0 < c[4] and c[2] > 0
        assert not any(c[i] for i in (1, 3, 5, 6, 7, 8, 9))

        def row(x):
            return c[0] + (c[2] + x*c[4]) * ((a*x + b)//d)

        if seed == 835773:
            assert sign(8) == 1465 and sign(12) == 1657
            assert divmod(a*6+b, d) == (16, 0) and row(6) == 4840

        for length in lengths:
            curve = app.curve(seed, length)
            rounded = app.rounded(seed, length)
            assert curve == (length, expr) and rounded == (length, a, b, d, c)
            signs = specialist.solve_curve(curve)
            seats = specialist.solve_rounded(rounded)
            assert type(signs) is int and signs == app.curve_direct(seed, length)
            assert type(seats) is int and seats == app.rounded_direct(seed, length)

        # Beyond stop 20 the plaza test is positive and increasing.
        assert (21*aa + bb)*21 + cc > 0 and 42*aa + bb > 0
        premium = sum(sign(x) - stake - travel*x for x in range(21))
        signs = specialist.solve_curve((limit, expr))
        assert type(signs) is int and signs == stake*limit + travel*comb(limit, 2) + premium
        assert signs - specialist.solve_curve((limit-1, expr)) == sign(limit-1)

        # Every d rows the chair count increases by a. Each residue class
        # has quadratic cost, determined by its first three observations.
        expected = 0
        for r in range(d):
            count = 1 + (limit-1-r)//d
            p, q, s = row(r), row(r+d), row(r+2*d)
            expected += count*p + comb(count, 2)*(q-p) + comb(count, 3)*(s-2*q+p)
        seats = specialist.solve_rounded((limit, a, b, d, c))
        assert type(seats) is int and seats == expected
        assert seats - specialist.solve_rounded((limit-1, a, b, d, c)) == row(limit-1)
