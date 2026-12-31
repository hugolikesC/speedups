"""Exact aggregate for the fixed inventory exposure expression."""


def solve(tables, expr):
    """Use the CJ column order and formula documented in README.md."""
    if not all(tables):
        return 0
    inventory, windows, quotes = tables[:3]
    n, m, k = len(inventory), len(windows), len(quotes)

    # Weighted day moments. The two weights can be arbitrary signed integers.
    h0 = h1 = h2 = 0
    for early, late, on_time, delayed in windows:
        a = on_time * early
        b = delayed * late
        h0 += on_time + delayed
        h1 += a + b
        h2 += a * early + b * late

    if h0 or h1:
        stock_sum = demand_sum = stock_sq = demand_sq = cross = 0
        for stock, reserved, daily, target in inventory:
            base = stock - reserved - target
            stock_sum += base
            demand_sum += daily
            stock_sq += base * base
            demand_sq += daily * daily
            cross += base * daily

        units_sum = units_sq = cost = 0
        for cartons, pack, price, freight in quotes:
            units = cartons * pack
            units_sum += units
            units_sq += units * units
            cost += cartons * price + freight

        risk = k * (h0 * stock_sq - 2 * h1 * cross + h2 * demand_sq)
        risk += 2 * units_sum * (h0 * stock_sum - h1 * demand_sum)
        risk += n * h0 * units_sq
    else:
        # Only the squared demand can remain in the penalty.
        cost = sum(c * price + fee for c, _, price, fee in quotes)
        risk = k * h2 * sum(d * d for _, _, d, _ in inventory) if h2 else 0

    total = 100 * n * m * cost + risk
    for unused in tables[3:]:
        total *= len(unused)
    return total
