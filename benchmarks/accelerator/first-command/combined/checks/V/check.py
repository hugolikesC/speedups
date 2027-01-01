"""Check warehouse trip and staging totals against individual operations."""


def check(app, specialist):
    lengths = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 14, 18, 19, 20, 500, 3001)
    limit = 10**15
    for seed in (79423, 79427, 79439, 79451, 79613, 79847, 80221):
        curve = app.curve(seed, limit)
        rounded = app.rounded(seed, limit)
        size, (op, handle, trip) = curve
        branch, relation, square, rate, intercept, foot, cart = trip
        _, walk, bay = foot
        _, startup, (_, ride, _) = cart
        assert type(size) is int and size == limit
        assert (op, branch, relation, square) == ("+", "if", "<=", 0)
        assert foot == ("*", walk, ("+", "x", 1))
        assert cart == ("+", startup, ("*", ride, bay))
        for k in (handle, square, rate, intercept, walk, startup, ride):
            assert type(k) is int and abs(k) <= 10**6
        assert 2 <= ride <= 3 and 2 <= rate == walk - ride <= 5
        assert 12 <= startup <= 36 and 5 <= handle <= 20
        assert intercept == rate - startup < 0

        size, incoming, offset, capacity, costs = rounded
        initial = offset - incoming - capacity + 1
        assert type(costs) is tuple and len(costs) == 10
        assert all(type(k) is int for k in (size, incoming, offset, capacity, *costs))
        assert size == limit and capacity in (12, 16, 24, 36, 48)
        assert 0 <= initial < capacity and 0 < incoming < 4 * capacity
        assert incoming % capacity and costs[2] in (5, 10, 15, 20)
        assert all(k == 0 for i, k in enumerate(costs) if i != 2)

        # The last stop is bay x+1. The last delivery is also number x+1.
        trip_cost = handle + min(walk * limit, startup + ride * limit)
        full, loose = divmod(initial + incoming * limit, capacity)
        holding_cost = costs[2] * (full + bool(loose))
        for make, direct, solve, large, increment in (
            (app.curve, app.curve_direct, specialist.solve_curve, curve, trip_cost),
            (app.rounded, app.rounded_direct, specialist.solve_rounded, rounded, holding_cost),
        ):
            for n in lengths:
                data = make(seed, n)
                assert data == (n, *large[1:])
                got = solve(data)
                assert type(got) is int and got == direct(seed, n), (seed, n, data)
            previous = make(seed, limit - 1)
            assert previous == (limit - 1, *large[1:])
            before, after = solve(previous), solve(large)
            assert type(before) is type(after) is int
            assert after - before == increment, (seed, large)
