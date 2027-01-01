"""Check the gallery totals by evaluating single rows and their differences."""


def _price(node, x):
    if node == "x":
        return x
    if type(node) is int:
        assert abs(node) <= 10**6
        return node
    assert type(node) is tuple
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        assert test == "<=" and all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        return _price(yes if (a*x + b)*x + c <= 0 else no, x)
    op, left, right = node
    assert op in ("+", "*")
    lhs, rhs = _price(left, x), _price(right, x)
    return lhs + rhs if op == "+" else lhs * rhs


def _quadratic(term, start, step, size):
    # Sum a sequence with constant second differences from three samples.
    a, b, c = (term(start + step*i) for i in range(3))
    pairs = size*(size-1)//2
    return size*a + pairs*(b-a) + pairs*(size-2)//3*(c-2*b+a)


def _huge(solve, data, term, expected):
    n = data[0]
    now = solve(data)
    previous = solve((n-1,) + data[1:])
    assert type(now) is type(previous) is int
    assert now - previous == term(n-1)
    assert now == expected


def check(app, specialist):
    size = 10**15
    seeds = (8310820, 8310782, 8310783, 8310857, 8310833, 8310786, 8310787, 8310792, 8310793)
    for seed in seeds:
        curve, wiring = app.curve(seed, size), app.rounded(seed, size)
        _, tree = curve
        _, a, b, d, weights = wiring
        assert type(curve) is type(wiring) is tuple
        assert type(curve[0]) is type(wiring[0]) is int and curve[0] == wiring[0] == size
        assert all(type(k) is int for k in (a, b, d, *weights))
        assert a in (2, 3, 4) and d in (8, 12, 16) and d <= b <= 47
        assert type(weights) is tuple and len(weights) == 10 and max(map(abs, weights)) <= 10**6
        assert weights[2] > 0 and weights[4] > 0
        assert tree[0] == tree[1][0] == "*" and tree[2][0] == "if"
        for add, base, (multiply, step, variable) in tree[1][1:]:
            assert (add, multiply, variable) == ("+", "*", "x")
            assert 38 <= base <= 72 and 1 <= step <= 3
        _, _, p, q, r, low, high = tree[2]
        assert p > 0 and q > 0 and r < 0 and 0 < low < high
        switch = next(x for x in range(65) if p*x*x + q*x + r > 0)
        full = next(x for x in range(d) if (a*x + b + 1) % d == 0)

        def price(x):
            return _price(tree, x)

        def cable(x):
            y = (a*x + b)//d
            terms = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
            return sum(v*t for v, t in zip(weights, terms))

        for n in (0, 1, full, full+1, full+2, switch-1, switch, switch+1, 500, 2999):
            panel, row = app.curve(seed, n), app.rounded(seed, n)
            assert type(panel[0]) is type(row[0]) is int
            assert panel == (n, tree) and row == (n,) + wiring[1:]
            bill, length = specialist.solve_curve(panel), specialist.solve_rounded(row)
            assert type(bill) is type(length) is int
            assert bill == app.curve_direct(seed, n), (seed, n, "curve")
            assert length == app.rounded_direct(seed, n), (seed, n, "rounded")

        # The rate stays fixed after the switch. On each residue modulo d
        # the number of hubs is affine, so cable use is quadratic.
        prefix = sum(price(x) for x in range(switch))
        total = prefix + _quadratic(price, switch, 1, size-switch)
        _huge(specialist.solve_curve, curve, price, total)
        total = sum(_quadratic(cable, i, d, (size-1-i)//d + 1) for i in range(d))
        _huge(specialist.solve_rounded, wiring, cable, total)
