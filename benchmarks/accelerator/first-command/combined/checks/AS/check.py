"""Check bakery totals and the marginal charge of the final order."""


def _tree(node, x):
    """Return the value, degree, node count and depth for the bakery syntax."""
    if type(node) is int:
        assert abs(node) <= 10**6
        return node, 0, 1, 1
    if node == "x":
        return x, 1, 1, 1
    assert type(node) is tuple and len(node) in (3, 7)
    left, p, size, depth = _tree(node[-2], x)
    right, q, other, height = _tree(node[-1], x)
    degree = max(p, q)
    if node[0] == "if":
        assert len(node) == 7 and node[1] == ">"
        a, b, c = node[2:5]
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        assert a > 0 and b > 0 and c < 0
        value = left if a*x*x + b*x + c > 0 else right
    else:
        assert len(node) == 3 and node[0] in ("+", "*")
        if node[0] == "*":
            value, degree = left * right, p + q
        else:
            value = left + right
    return value, degree, size + other + 1, max(depth, height) + 1


def _last_curve(job):
    n, tree = job
    assert tree[0] == "if"
    value, degree, size, depth = _tree(tree, max(0, n - 1))
    assert degree <= 5 and size <= 40 and depth <= 12
    return value


def _last_rounded(job):
    n, a, b, d, c = job
    assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, d))
    assert 0 < a < d and type(c) is tuple and len(c) == 10
    assert all(type(v) is int and abs(v) <= 10**6 for v in c)
    assert c[0] < 0 and c[1] < 0 and c[2] > 0 and c[4] > 0
    x = max(0, n - 1)
    y = (a*x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k*v for k, v in zip(c, terms))


def check(app, specialist):
    for make, direct, solve, last in (
        (app.curve, app.curve_direct, specialist.solve_curve, _last_curve),
        (app.rounded, app.rounded_direct, specialist.solve_rounded, _last_rounded),
    ):
        for seed in (21691, 21693, 21694, 21698, 21719, 21789):
            previous = 0
            for n in (*range(20), 500, 3007):
                job = make(seed, n)
                assert type(job) is tuple and type(job[0]) is int and job[0] == n
                delta = last(job)
                total = solve(job)
                assert type(total) is int and total == direct(seed, n), (seed, n)
                if 0 < n < 20:
                    assert total - previous == delta, (seed, n)
                previous = total
        job = make(21789, 10**15)
        assert job[0] == 10**15
        prior = (job[0] - 1, *job[1:])
        full, before = solve(job), solve(prior)
        assert type(full) is int and type(before) is int
        assert full - before == last(job)
