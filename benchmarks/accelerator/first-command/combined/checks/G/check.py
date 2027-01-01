"""Independent checks for anthology press quotes and bulletin postage."""


def _quote(t, x):
    # Return value, degree, node count and depth of a single quote.
    if t == "x":
        return x, 1, 1, 1
    if type(t) is int:
        assert abs(t) <= 10**6
        return t, 0, 1, 1
    assert type(t) is tuple and t[0] in ("+", "*")
    _, left, right = t
    a, p, i, u = _quote(left, x)
    b, q, j, v = _quote(right, x)
    value, degree = (a + b, max(p, q)) if t[0] == "+" else (a * b, p + q)
    return value, degree, i + j + 1, 1 + max(u, v)


def _press(test, x):
    _, _, a, b, c, left, right = test
    first, p, i, u = _quote(left, x)
    second, q, j, v = _quote(right, x)
    assert max(p, q) <= 2 and i + j + 1 <= 40 and max(u, v) + 1 <= 12
    assert first - second == a*x*x + b*x + c
    return min(first, second)


def _post(data, x):
    _, insert, b, band, c = data
    grams = insert*x + b - band + 1
    whole, partial = divmod(grams, band)
    return c[0] + c[1]*x + (whole + (partial != 0)) * (c[2] + c[4]*x)


def _quadratic(term, first, stride, count):
    # Three samples determine a quadratic on this progression.
    a, b, c = (term(first + i*stride) for i in range(3))
    pairs = count * (count - 1) // 2
    return count*a + pairs*(b-a) + pairs*(count-2)//3 * (c-2*b+a)


def check(app, specialist):
    limit = 10**15
    for seed in (103, 157, 317, 322, 325, 369, 449, 710, 1015):
        curve = app.curve(seed, limit)
        mail = app.rounded(seed, limit)
        _, test = curve
        assert type(test) is tuple and test[:2] == ("if", "<=")
        assert all(type(t) is int and abs(t) <= limit for t in test[2:5])
        assert test[2] > 0 and test[4] < 0 and 324*test[2] + 18*test[3] + test[4] > 0
        _, a, b, d, c = mail
        assert all(type(t) is int for t in (a, b, d)) and 0 < a < d <= 100 and 0 < b <= limit
        assert type(c) is tuple and len(c) == 10 and c[3] == 0 and not any(c[5:])
        assert all(type(t) is int and abs(t) <= 10**6 for t in c) and c[4] > 0
        if seed == 317:
            assert a + b - d + 1 == d  # Exactly one band at issue index one.
        if seed == 369:
            assert test[3] < 0  # Negative linear coefficient in the quote gap.

        def price(x):
            return _press(test, x)

        def postage(x):
            return _post(mail, x)

        # After index 17 offset always wins. Each d-step mailing progression
        # gains exactly a weight bands per step, giving another quadratic.
        bill = sum(price(x) for x in range(18)) + _quadratic(price, 18, 1, limit-18)
        fees = sum(_quadratic(postage, j, d, 1+(limit-1-j)//d) for j in range(d))
        for make, direct, solve, data, term, expected in (
            (app.curve, app.curve_direct, specialist.solve_curve, curve, price, bill),
            (app.rounded, app.rounded_direct, specialist.solve_rounded, mail, postage, fees),
        ):
            assert type(data) is tuple and type(data[0]) is int and data[0] == limit
            for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 18, 126, 500, 3001):
                sample = make(seed, n)
                assert sample == (n,) + data[1:]
                got = solve(sample)
                assert type(got) is int and got == direct(seed, n), (seed, n, make.__name__)
            total = solve(data)
            assert type(total) is int and total == expected, (seed, limit, make.__name__)
            previous = solve((limit-1,) + data[1:])
            assert type(previous) is int and total - previous == term(limit-1)
