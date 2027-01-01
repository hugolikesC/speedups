"""Budget daily cooler rentals in cents for a fruit cooperative.

During the opening harvest, daily crate deliveries rise at a steady rate.
Fruit ships each evening, so each day needs its own whole number of coolers.
A seasonal energy surcharge per cooler peaks on the hottest forecast day
and falls quadratically to zero on either side. Coolers beyond the orchard
depot's stock cost extra. Some suppliers also charge one daily dispatch
fee when the extra order exceeds the regular shuttle's capacity.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((18, 24, 30, 36))
    first = rng.randint(8, capacity + 8)
    growth = rng.randint(3, capacity // 3)
    rent = rng.randrange(1200, 3201, 50)

    peak = rng.randint(18, 36)
    span = rng.randint(6, 14)
    factor = rng.randint(2, 5)
    distance = ("-", "x", peak)
    margin = ("-", span * span, ("*", distance, distance))
    heat = ("if", "x", "<", 1, -2 * peak, peak * peak - span * span,
            ("*", factor, margin), 0)
    hire = ("*", "y", ("+", rent, heat))

    local = rng.randint(3, 7)
    premium = rng.randrange(250, 751, 25)
    extra = ("*", premium, ("-", "y", local))
    if rng.randrange(2):
        shuttle = rng.randint(3, 6)
        fee = rng.randrange(3000, 8001, 100)
        dispatch = ("if", "y", ">", 0, 1, -(local + shuttle), fee, 0)
        extra = ("+", extra, dispatch)
    supply = ("if", "y", ">", 0, 1, -local, extra, 0)

    # A partly filled cooler is rented for the entire day.
    return n, growth, first + capacity - 1, capacity, ("+", hire, supply)


def direct(n, a, b, d, expr):
    _, hire, supply = expr
    _, rent, heat = hire[2]
    _, factor, margin = heat[6]
    span_squared = margin[1]
    peak = -heat[4] // 2

    local = -supply[5]
    extra = supply[6]
    shuttle = fee = 0
    if extra[0] == "+":
        _, extra, dispatch = extra
        shuttle = -dispatch[5] - local
        fee = dispatch[6]
    premium = extra[1]

    crates = b - d + 1
    total = 0
    for day in range(n):
        full, leftover = divmod(crates, d)
        coolers = full + (leftover != 0)
        heat_units = max(0, span_squared - (day - peak) ** 2)
        total += coolers * (rent + factor * heat_units)
        borrowed = max(0, coolers - local)
        total += borrowed * premium
        if fee and borrowed > shuttle:
            total += fee
        crates += a
    return total
