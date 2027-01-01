"""Independent checks for protective film and shipping costs."""


def _bounded(value, bound):
    return type(value) is int and abs(value) <= bound


def _panel(node, x):
    # Return a point value, degree on each piece, node count and depth.
    if node == "x":
        return x, 1, 1, 1
    if _bounded(node, 10**6):
        return node, 0, 1, 1
    assert type(node) is tuple and node[0] in ("+", "*", "if")
    if node[0] == "if":
        _, test, a, b, c, left, right = node
        assert test == ">" and a > 0 and b > 0 and c < 0
        assert all(_bounded(i, 10**15) for i in (a, b, c))
    else:
        _, left, right = node
    u, du, nu, hu = _panel(left, x)
    v, dv, nv, hv = _panel(right, x)
    degree = max(du, dv)
    if node[0] == "if":
        value = u if (a*x + b)*x + c > 0 else v
    elif node[0] == "+":
        value = u + v
    else:
        value, degree = u*v, du + dv
    return value, degree, 1 + nu + nv, 1 + max(hu, hv)


def _shipment(data, x):
    _, a, b, d, costs = data
    assert all(_bounded(i, 10**15) for i in (a, b, d))
    assert 0 < a < d and b == a + d - 1
    assert type(costs) is tuple and len(costs) == 10 and costs[2] > 0
    assert all(_bounded(i, 10**6) for i in costs)
    y = (a*x + b) // d
    weights = (1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3)
    return sum(k*w for k, w in zip(costs, weights))


def check(app, specialist):
    film, packing = specialist.solve_curve, specialist.solve_rounded
    for seed in (3203, 3246, 3271, 3607, 5338):
        _, panels, _, capacity, _ = app.rounded(seed, 0)
        assert 4 <= panels <= 10 and 12 <= capacity <= 22
        full = next(k for k in range(1, 23) if k*panels % capacity == 0)
        for n in sorted({0, 1, 3, 4, 5, full-1, full, full+1, 500, 2993}):
            curve, rounded = app.curve(seed, n), app.rounded(seed, n)
            assert type(curve) is type(rounded) is tuple
            assert type(curve[0]) is type(rounded[0]) is int and curve[0] == rounded[0] == n
            _, degree, size, depth = _panel(curve[1], 0)
            assert degree <= 5 and size <= 40 and depth <= 12
            _shipment(rounded, 0)
            f, p = film(curve), packing(rounded)
            assert type(f) is type(p) is int
            assert f == app.curve_direct(seed, n), ("film", seed, n)
            assert p == app.rounded_direct(seed, n), ("packing", seed, n)
            if n <= 22:
                assert f == sum(_panel(curve[1], x)[0] for x in range(n))
                assert p == sum(_shipment(rounded, x) for x in range(n))

    # Six copies at exact bench capacity, then two faces on the next bay.
    f3, f4, f5 = (film(app.curve(5338, n)) for n in (3, 4, 5))
    assert (f4-f3, f5-f4) == (34200, 90000)
    p6, p7, p8 = (packing(app.rounded(5338, n)) for n in (6, 7, 8))
    assert (p7-p6, p8-p7) == (3270, 4080)

    n = 10**15
    curve, rounded = app.curve(5338, n), app.rounded(3246, n)
    assert curve[0] == rounded[0] == n
    assert film(curve) - film((n-1, curve[1])) == _panel(curve[1], n-1)[0]
    assert packing(rounded) - packing((n-1, *rounded[1:])) == _shipment(rounded, n-1)
