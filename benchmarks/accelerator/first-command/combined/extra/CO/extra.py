"""Bouquet assembly and water delivery plans for a flower market cooperative."""

from random import Random as _Random


def _festival(seed):
    rng = _Random(seed)
    radius = rng.randint(4, 6)
    day = radius + rng.randint(0, 3)
    base = rng.randint(40, 95)
    gain = rng.randint(2, 5)
    spare = rng.randint(1, gain * radius * radius - 1)
    regular = rng.randint(45, 80)
    premium = rng.randint(15, 35)
    return day, radius, base, gain, spare, regular, premium


def curve(seed, n):
    """Budget assembly wages in cents over n days around a spring festival."""
    day, radius, base, gain, spare, regular, premium = _festival(seed)
    # Orders above the daily baseline peak on the festival day.
    offset = ("-", "x", day)
    peak = gain * radius * radius
    surge = ("-", peak, ("*", gain, ("*", offset, offset)))
    constant = peak - gain * day * day
    extra = ("if", ">", -gain, 2 * day * gain, constant, surge, 0)

    # Only bouquets beyond the regular team's spare capacity earn a premium.
    overtime = ("if", ">", -gain, 2 * day * gain, constant - spare,
                ("-", surge, spare), 0)
    wages = ("*", regular, ("+", base, extra))
    return n, ("+", wages, ("*", premium, overtime))


def curve_direct(seed, n):
    """Count the bouquets paid at each rate day by day."""
    day, radius, base, gain, spare, regular, premium = _festival(seed)
    capacity = base + spare
    cost = 0
    for x in range(n):
        distance = abs(x - day)
        orders = base
        if distance < radius:
            orders += gain * (radius - distance) * (radius + distance)
        standard = min(orders, capacity)
        cost += standard * regular + (orders - standard) * (regular + premium)
    return cost


def _aisle(seed):
    rng = _Random(seed)
    first = rng.randint(4, 12)
    step = rng.randint(1, 3)
    capacity = rng.randint(5, 9)
    entrance = rng.randint(8, 18)
    spacing = rng.randint(2, 5)
    pour = rng.randint(3, 7)
    return first, step, capacity, entrance, spacing, pour


def rounded(seed, n):
    """Plan seconds to water n displays arranged by increasing vase count."""
    first, step, capacity, entrance, spacing, pour = _aisle(seed)
    # Each can fills capacity vases. Even a partial can needs a round trip
    # from the tap. Entrance and spacing are one-way walking times in seconds.
    c = (first * pour, step * pour, 2 * entrance, 0, 2 * spacing, 0, 0, 0, 0, 0)
    return n, step, first + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Count full cans and any last partial can separately at each stall."""
    first, step, capacity, entrance, spacing, pour = _aisle(seed)
    seconds = 0
    for x in range(n):
        vases = first + step * x
        trips, leftover = divmod(vases, capacity)
        if leftover:
            trips += 1
        walk = entrance + x * spacing
        seconds += trips * 2 * walk + vases * pour
    return seconds
