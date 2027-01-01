"""Independent checks for decorated mugs and packed deliveries."""


def _seconds(node, x):
    if node == "x":
        return x
    if type(node) is int:
        assert abs(node) <= 10**6
        return node
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        assert (a, b) == (0, 1) and op in ("<", ">=")
        assert all(type(v) is int and abs(v) <= 10**15 for v in (a, b, c))
        value = a*x*x + b*x + c
        use = value < 0 if op == "<" else value >= 0
        return _seconds(yes if use else no, x)
    op, left, right = node
    u, v = _seconds(left, x), _seconds(right, x)
    return {"+": u + v, "-": u - v, "*": u * v}[op]


def _grams(data, x):
    _, growth, offset, capacity, c = data
    packs = offset - capacity + 1 + growth*x
    full, partial = divmod(packs, capacity)
    return c[0] + c[1]*x + (full + bool(partial))*c[2]


def _valid(n, curve, rounded):
    assert type(curve[0]) is type(rounded[0]) is int
    assert curve[0] == rounded[0] == n and 0 <= n <= 10**15
    _, a, b, d, c = rounded
    assert all(type(v) is int for v in (a, b, d))
    assert d in (6, 8, 12) and 0 < a < d and 4 <= b - d + 1 <= 24
    assert type(c) is tuple and len(c) == 10 and c[2] > 0 and not any(c[3:])
    assert all(type(v) is int and abs(v) <= 10**6 for v in c)
    logo = curve[1][2]
    assert 0 <= -logo[4] <= -logo[5][4] <= n
    assert 3 <= -curve[1][1][2][4] <= 9


def check(app, specialist):
    for seed in (13723, 30421, 51827, 95741, 42711, 91237):
        for n in (*range(15), 500, 2999):
            curve, rounded = app.curve(seed, n), app.rounded(seed, n)
            _valid(n, curve, rounded)
            seconds = specialist.solve_curve(curve)
            grams = specialist.solve_rounded(rounded)
            assert type(seconds) is int and type(grams) is int
            assert seconds == app.curve_direct(seed, n), (seed, n, "curve")
            assert grams == app.rounded_direct(seed, n), (seed, n, "rounded")

    # Pick a step at which neither crest boundary moves in the generator.
    n, seed = 10**15 - 4, 91237
    curve, rounded = app.curve(seed, n), app.rounded(seed, n)
    _valid(n, curve, rounded)
    prior = app.curve(seed, n - 1)
    assert prior[1] == curve[1]
    seconds = specialist.solve_curve(curve)
    assert type(seconds) is int
    assert seconds - specialist.solve_curve(prior) == _seconds(curve[1], n - 1)
    previous = app.rounded(seed, n - 1)
    assert previous[1:] == rounded[1:]
    weight = specialist.solve_rounded(rounded)
    assert type(weight) is int
    assert weight - specialist.solve_rounded(previous) == _grams(rounded, n - 1)

    # Count constant runs after the first nine mugs. For dispatches one
    # capacity apart, the weekly masses form an arithmetic progression.
    logo = curve[1][2]
    cuts = sorted({*range(10), -logo[4], -logo[5][4], n})
    assert seconds == sum((j-i)*_seconds(curve[1], i) for i, j in zip(cuts, cuts[1:]))
    d = rounded[3]
    twice = 0
    for x in range(d):
        k = (n-1-x)//d + 1
        twice += k * (_grams(rounded, x) + _grams(rounded, x + (k-1)*d))
    assert weight * 2 == twice
