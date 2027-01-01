"""Independent point and small-prefix checks for the grooming estimates."""


def _section(node, x, depth=1):
    """Return the charge at x, polynomial degree bound and subtree size."""
    assert depth <= 12
    if type(node) is int:
        assert abs(node) <= 10**6
        return node, 0, 1
    if node == "x":
        return x, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, sign, a, b, c, yes, no = node
        assert sign in ("<", ">=")
        assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, c))
        assert (a, b) == (0, 1) and c <= 0
        value = a * x * x + b * x + c
        choose = value < 0 if sign == "<" else value >= 0
        u, du, nu = _section(yes, x, depth + 1)
        v, dv, nv = _section(no, x, depth + 1)
        return (u if choose else v), max(du, dv), 1 + nu + nv
    op, left, right = node
    u, du, nu = _section(left, x, depth + 1)
    v, dv, nv = _section(right, x, depth + 1)
    if op == "+":
        return u + v, max(du, dv), 1 + nu + nv
    assert op == "*"
    return u * v, du + dv, 1 + nu + nv


def _lane(data, x):
    _, a, b, d, c = data
    assert all(type(k) is int and abs(k) <= 10**15 for k in (a, b, d))
    assert d > 0 and a % d and type(c) is tuple and len(c) == 10
    assert all(type(k) is int and abs(k) <= 10**6 for k in c)
    assert any(c[i] for i in (2, 4, 5, 7, 8, 9))
    y = (a * x + b) // d
    terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k * t for k, t in zip(c, terms))


def check(app, specialist):
    seeds = (430913, 807653, 930481, 642013, 933307)
    sizes = (0, 1, 2, 3, 5, 6, 7, 18, 19, 20, 500, 2999)
    jobs = (
        (app.curve, app.curve_direct, specialist.solve_curve, 2, 10**15 - 10),
        (app.rounded, app.rounded_direct, specialist.solve_rounded, 5, 10**15),
    )
    for make, direct, solve, arity, huge in jobs:
        for seed in seeds:
            for n in sizes + ((huge,) if seed == 930481 else ()):
                data = make(seed, n)
                assert type(data) is tuple and len(data) == arity
                assert type(data[0]) is int and data[0] == n and 0 <= n <= 10**15
                x = max(0, n - 1)
                if arity == 2:
                    last, degree, count = _section(data[1], x)
                    assert degree <= 5 and count <= 40
                else:
                    last = _lane(data, x)
                    if seed == 930481 and n in (20, huge):
                        _, a, b, d, _ = data
                        # The previous lane filled an exact number of rolls.
                        prior = a * (x - 1) + b
                        assert (prior + 1) % d == 0
                        assert (a * x + b) // d == prior // d + 1
                got = solve(data)
                assert type(got) is int
                if n == huge:
                    # Trail cuts depend on n. Both lengths use identical cuts here.
                    prev = make(seed, n - 1)
                    assert prev == (n - 1,) + data[1:]
                    before = solve(prev)
                    assert type(before) is int and got - before == last, (seed, n, data)
                else:
                    assert got == direct(seed, n), (seed, n, data)
