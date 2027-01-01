"""Independent checks on the tile workshop calculations."""

from math import gcd


def _point(tree, x):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return tree
    if tree == "x":
        return x
    assert type(tree) is tuple
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        assert op in ("<", ">=")
        assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, c))
        negative = (a * x + b) * x + c < 0
        left, right = _point(yes, x), _point(no, x)
        return left if negative == (op == "<") else right
    op, left, right = tree
    u, v = _point(left, x), _point(right, x)
    return {"+": u + v, "-": u - v, "*": u * v}[op]


def check(app, specialist):
    limit = 10**15
    for seed in (317, 413, 572, 829, 120853, 214307, 481927, 1976491):
        for n in (*range(11), 17, 31, 32, 33, 500, 2987):
            for make, solve, direct in (
                (app.curve, specialist.solve_curve, app.curve_direct),
                (app.rounded, specialist.solve_rounded, app.rounded_direct),
            ):
                data = make(seed, n)
                assert type(data[0]) is int and data[0] == n
                actual, expected = solve(data), direct(seed, n)
                assert type(actual) is int and actual == expected, (seed, data, actual, expected)

        # Freeze the tree. Rebuilding it for one fewer order would also
        # move the closing window and change an earlier inspection.
        n, tree = app.curve(seed, limit)
        assert type(n) is int and n == limit
        total = specialist.solve_curve((n, tree))
        previous = specialist.solve_curve((n - 1, tree))
        assert type(total) is int and total - previous == _point(tree, n - 1)
        # Once the windows separate, lengthening a generated lot adds a sample.
        start = app.curve_direct(seed, 11)
        increment = app.curve_direct(seed, 12) - start
        assert total == start + (n - 11) * increment

        n, a, b, d, c = app.rounded(seed, limit)
        assert n == limit and all(type(v) is int for v in (n, a, b, d))
        assert 0 < a < d <= 32 and abs(b) <= limit
        assert type(c) is tuple and c[2] and c[3:] == (0,) * 7
        assert all(type(v) is int and abs(v) <= 10**6 for v in c)
        if seed == 481927:
            # The third order fills four boards exactly. The next needs five.
            assert 2 * a + b + 1 == 5 * d and (3 * a + b) // d == 5
        x = n - 1
        cost = c[0] + c[1] * x + c[2] * ((a * x + b) // d)
        total = specialist.solve_rounded((n, a, b, d, c))
        previous = specialist.solve_rounded((x, a, b, d, c))
        assert type(total) is int and total - previous == cost

        # A full period preserves every leftover count. Every order in the
        # next period therefore carries the same extra cost.
        period = d // gcd(a, d)
        blocks, rest = divmod(n, period)
        rise = c[1] * period + c[2] * (a * period // d)
        expected = blocks * app.rounded_direct(seed, period) + app.rounded_direct(seed, rest)
        expected += rise * (period * blocks * (blocks - 1) // 2 + rest * blocks)
        assert total == expected, seed
