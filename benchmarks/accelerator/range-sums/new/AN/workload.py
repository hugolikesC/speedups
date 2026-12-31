"""Payload distance for all contiguous relief runs on a truck route."""


def generate(seed, n):
    # The first delivery is a short trip from the depot. Later stops
    # are spaced an even number of kilometres apart along the road.
    plan = seed * 74917
    kilograms = 120 + 10 * (plan & 15)
    first_km = 3 + ((plan >> 5) & 7)
    half_spacing = 2 + ((plan >> 9) & 3)
    last = ("var", 0)
    first = ("var", 1)
    deliveries = ("+", ("-", last, first), 1)
    mean_km = ("+", first_km, ("*", half_spacing, ("+", first, last)))
    return ((n,), (1, 1)), ("*", kilograms, ("*", deliveries, mean_km))


def direct(bounds, expr):
    _, kilograms, shipment = expr
    _, deliveries, mean_km = shipment
    _, first_km, spacing_term = mean_km
    half_spacing = spacing_term[1]
    total = 0
    for last in range(bounds[0][0]):
        count = last + deliveries[2]
        base = first_km + half_spacing * last
        for first in range(last + bounds[1][0]):
            total += kilograms * (count - first) * (base + half_spacing * first)
    return total
