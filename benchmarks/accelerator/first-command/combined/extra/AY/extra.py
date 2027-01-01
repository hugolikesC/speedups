"""Bench repair wages and picnic table deliveries for a park workshop."""

import random


def _repair_plan(seed):
    draw = random.Random(2 * seed).randint
    benches = draw(4, 11)
    minutes = draw(12, 30)
    wear = draw(1, 2)
    regular = 60 * draw(6, 10)
    rate = draw(36, 54)
    premium = draw(12, 28)
    return benches, minutes, wear, regular, rate, premium


def curve(seed, n):
    """Price daily bench batches from smaller, lighter repairs to heavier ones.

    Each day adds one bench and increases the repair minutes per bench by
    a fixed amount. Only minutes beyond the daily allowance earn a premium.
    """
    benches, minutes, wear, regular, rate, premium = _repair_plan(seed)
    work = ("*", ("+", benches, "x"), ("+", minutes, ("*", wear, "x")))
    overtime = ("if", ">", wear, minutes + benches * wear,
                benches * minutes - regular, ("-", work, regular), 0)
    return n, ("+", ("*", rate, work), ("*", premium, overtime))


def curve_direct(seed, n):
    """Pay the crew in cents at the regular and overtime rates each day."""
    benches, minutes, wear, regular, rate, premium = _repair_plan(seed)
    total = 0
    for day in range(n):
        work = (benches + day) * (minutes + wear * day)
        if work <= regular:
            total += rate * work
        else:
            total += rate * regular + (rate + premium) * (work - regular)
    return total


def _delivery_plan(seed):
    draw = random.Random(2 * seed + 1).randint
    first = draw(1, 15)
    growth = draw(1, 3)
    capacity = draw(4, 8)
    loading = draw(120, 440)
    trip = draw(2000, 5400)
    distance_fee = draw(100, 350)
    return first, growth, capacity, loading, trip, distance_fee


def rounded(seed, n):
    """Budget separate loads of picnic tables for successively larger parks.

    The parks lie along a road at equal intervals from the workshop. Each
    extra interval adds a fixed fee per trip. A partial load needs a full trip.
    """
    first, growth, capacity, loading, trip, distance_fee = _delivery_plan(seed)
    costs = (first * loading, growth * loading, trip, 0, distance_fee,
             0, 0, 0, 0, 0)
    return n, growth, first + capacity - 1, capacity, costs


def rounded_direct(seed, n):
    """Charge loading per table and travel per round trip, both in cents."""
    first, growth, capacity, loading, trip, distance_fee = _delivery_plan(seed)
    total = 0
    for park in range(n):
        tables = first + growth * park
        loads, leftover = divmod(tables, capacity)
        if leftover:
            loads += 1
        total += loading * tables + loads * (trip + park * distance_fee)
    return total
