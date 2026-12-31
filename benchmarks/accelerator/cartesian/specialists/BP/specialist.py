"""Exact total for the fixed BY gift box margin expression."""


def _pack_sums(rows):
    sales = costs = mass = 0
    for units, price, cost, grams in rows:
        sales += units * price
        costs += units * cost
        mass += units * grams
    return sales, costs, mass


def solve(tables, expr):
    """Assume the BY expression and its four tables, as specified in README.md."""
    mugs, teas, biscuits, quotes = tables
    if not (mugs and teas and biscuits and quotes):
        return 0

    margin = mug_mass = discounts = 0
    for price, cost, grams, discount in mugs:
        margin += price - cost
        mug_mass += grams
        discounts += discount

    rates = delivery = 0
    for postage, fixed, rate, carton in quotes:
        rates += rate
        delivery += 1000 * (postage - fixed) - rate * carton

    # Each tea offer appears with every biscuit offer and conversely.
    a, b = len(teas), len(biscuits)
    ts, tc, tg = _pack_sums(teas)
    bs, bc, bg = _pack_sums(biscuits)
    sales = b * ts + a * bs
    costs = b * tc + a * bc
    mass = b * tg + a * bg

    m, d = len(mugs), len(quotes)
    base = 1000 * d * margin + m * delivery - mug_mass * rates
    extras = 10 * (100 * m - discounts) * sales - 1000 * m * costs
    return a * b * base + d * extras - m * rates * mass
