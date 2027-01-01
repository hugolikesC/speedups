"""Check the ferry forecasts with direct minute counts and bounded identities."""


def check(app, specialist):
    limit = 10**15
    for seed in (87493, 87497, 87498, 87499, 87503, 87505, 87514):
        n, tree = app.curve(seed, limit)
        _, _, a, b, c, _, cap = tree
        spaces, queue = cap[5:]
        excess, drop = queue[1], queue[2][1]
        peak = queue[2][2][1][2]
        assert n == limit and 6 <= peak <= 16 and 25 <= excess <= 75
        assert 8 <= spaces <= 24 and drop in (1, 2)
        assert (a, b, c) == (-drop, 2*drop*peak, excess - drop*peak**2)
        assert cap[2:5] == (a, b, c - spaces)
        assert all(type(v) is int for v in (a, b, c, spaces, excess, drop, peak))

        m, rate, first, capacity, coeff = app.rounded(seed, limit)
        assert m == limit and 16 <= capacity <= 40 and 3 <= rate <= 13
        assert 0 <= first - rate < capacity
        assert coeff == (first, rate, -capacity, 0, 0, 0, 0, 0, 0, 0)
        assert all(type(v) is int for v in (rate, first, capacity, *coeff))

        cars, bags = {}, {}
        for length in (*range(42), 500, 2999):
            curve = app.curve(seed, length)
            rounded = app.rounded(seed, length)
            assert curve == (length, tree)
            assert rounded == (length, rate, first, capacity, coeff)
            cars[length] = app.curve_direct(seed, length)
            bags[length] = app.rounded_direct(seed, length)
            lot = specialist.solve_curve(curve)
            dock = specialist.solve_rounded(rounded)
            assert type(lot) is int and lot == cars[length], (seed, length, "lot")
            assert type(dock) is int and dock == bags[length], (seed, length, "dock")

        # At x >= 25 even the latest possible peak is at least nine minutes away.
        x = limit - 1
        lot = specialist.solve_curve((limit, tree))
        prior = specialist.solve_curve((x, tree))
        assert type(lot) is type(prior) is int and lot == cars[25]
        assert lot - prior == min(spaces, max(0, (a*x+b)*x+c)), seed

        # After capacity minutes, the arrivals fill exactly rate complete carts.
        # Whole blocks therefore repeat even if a smaller period also exists.
        blocks, tail = divmod(limit, capacity)
        args = (rate, first, capacity, coeff)
        dock = specialist.solve_rounded((limit, *args))
        prior = specialist.solve_rounded((x, *args))
        assert type(dock) is type(prior) is int
        assert dock == blocks*bags[capacity] + bags[tail], seed
        y = (rate*x + first) // capacity
        assert dock - prior == coeff[0] + coeff[1]*x + coeff[2]*y, seed
