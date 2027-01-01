"""Independent checks for archive lighting and cart deliveries."""


def check(app, specialist):
    lengths = (*range(31), 500, 3001)
    for seed in (10907, 11027, 12007, 15319, 91663, 93427, 97307, 99499):
        _, expr = app.curve(seed, 0)
        op, watts, seconds = expr
        tag, cmp, a, b, c, older, led = watts
        assert (op, tag, cmp, a) == ("*", "if", "<=", 1)
        first, last = (x for x in range(1, 13) if x*x + b*x + c == 0)
        assert 1 <= first <= 3 and 2 <= last - first <= 9
        assert 40 <= older <= 65 and 9 <= led <= 18
        plus, (add, travel, doors), dwell = seconds
        assert (plus, add) == ("+", "+") and 15 <= dwell <= 40
        assert travel == ("*", travel[1], "x") and travel[1] in range(2, 11, 2)
        door = -doors[4]
        assert doors == ("if", ">=", 0, 1, -door, doors[5], 0)
        assert 4 <= door <= 16 and doors[5] in range(6, 19, 2)

        _, growth, offset, cap, coeff = app.rounded(seed, 0)
        boxes = offset - cap + 1
        assert 6 <= boxes <= 24 and 1 <= growth <= 4 and 8 <= cap <= 14
        handle = coeff[0] // boxes
        turn, distance = coeff[2], coeff[4]
        assert 5 <= handle <= 12 and 20 <= turn <= 45
        assert distance in range(4, 13, 2)
        assert coeff == (handle*boxes, handle*growth, turn, 0, distance, 0, 0, 0, 0, 0)

        for n in lengths:
            curve = app.curve(seed, n)
            rounded = app.rounded(seed, n)
            assert curve == (n, expr) and rounded == (n, growth, offset, cap, coeff)
            energy = specialist.solve_curve(curve)
            time = specialist.solve_rounded(rounded)
            assert type(energy) is int and energy == app.curve_direct(seed, n), (seed, n)
            assert type(time) is int and time == app.rounded_direct(seed, n), (seed, n)

        # For seed 93427 these end with an exact cart load and then a partial load.
        for n in (10**15 - 2, 10**15 - 1):
            x = n - 1
            power = older if first <= x <= last else led
            seconds_at_x = dwell + travel[1]*x + (doors[5] if x >= door else 0)
            curve = app.curve(seed, n)
            assert curve == (n, expr)
            delta = specialist.solve_curve(curve) - specialist.solve_curve((x, expr))
            assert delta == power * seconds_at_x, ("rack", seed, n)

            delivery = boxes + x * growth
            trips = 1 + (delivery - 1) // cap
            rounded = app.rounded(seed, n)
            assert rounded == (n, growth, offset, cap, coeff)
            delta = specialist.solve_rounded(rounded) - specialist.solve_rounded((x, *rounded[1:]))
            assert delta == handle * delivery + trips * (turn + distance * x), ("bay", seed, n)
