"""Delivery quotes for precast retaining wall panels."""

from random import Random


def generate(seed, n):
    """Return the panel count and the carrier's per-delivery quote in cents."""
    rng = Random(seed)
    dispatch = 100 * rng.randint(125, 185)
    per_bay = rng.randint(8, 22)
    crane_credit = -100 * rng.randint(30, 65)
    marshal = 100 * rng.randint(9, 25)

    # Positions and distances are in units of one two-metre wall bay.
    station = max(0, n - 1) * rng.randint(3, 7) // 10
    setback = rng.randint(3, 7)
    reach = rng.randint(8, 18)
    crossing = (n * rng.randint(4, 8) + 9) // 10

    fare = ("+", dispatch, ("*", per_bay, ("+", "x", 1)))
    offset = station * station + setback * setback - reach * reach
    unloading = ("if", "<=", 1, -2 * station, offset, crane_credit, 0)
    traffic = ("if", ">=", 0, 1, -crossing, marshal, 0)
    return n, ("+", fare, ("+", unloading, traffic))


def direct(n, expr):
    """Quote each trip along the access lane using the squared reach test."""
    _, fare, adjustments = expr
    _, dispatch, haul = fare
    per_bay = haul[1]
    _, unloading, traffic = adjustments
    station = -unloading[3] // 2
    span_squared = station * station - unloading[4]
    credit = unloading[5]
    crossing, marshal = -traffic[4], traffic[5]

    total = 0
    trip = dispatch
    for x in range(n):
        trip += per_bay
        total += trip
        along = x - station
        if along * along <= span_squared:
            total += credit
        if x >= crossing:
            total += marshal
    return total
