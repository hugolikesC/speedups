"""Feasible snowplow assignments and signed budget margins by home depot."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected a fleet of 1 to 8192 trucks")
    rng = Random(seed)

    # Depot code, cents per kg of salt, loading minutes and one-way minutes
    # to the common junction where all treatment loops start and finish.
    depots = tuple(
        (101 + 5 * i, rng.randint(9, 18), rng.randint(6, 18), rng.randint(3, 32))
        for i in range((n + 15) // 16)
    )

    # Hopper size and running rate vary together with vehicle class.
    capacities = ((1200, 1600, 2000), (2400, 2800, 3200), (4000, 5000, 6000))
    trucks = []
    for _ in range(n):
        yard = rng.choice(depots)[0]
        grade = rng.choice((1, 1, 2, 2, 2, 3))
        payload = rng.choice(capacities[grade - 1])
        rate = 5 * (10 + payload // 200 + 5 * grade + rng.randrange(4))
        trucks.append((yard, payload, grade, rate))

    # Rounding up to whole 100 kg loads creates ties with hopper ratings.
    # The route allowance uses standard rates and rounds to five dollars.
    routes = []
    for _ in range(n):
        lane_km = rng.randint(5, 75)
        salt = lane_km * rng.choice((40, 50, 60, 70, 80))
        load = 100 * ((salt + 99) // 100)
        clearing = lane_km * rng.choice((2, 3)) + rng.randint(5, 25)
        transfer = rng.randint(5, 25)
        estimate = 14 * load + 275 * (clearing + transfer + 45) + 2500
        budget = 500 * ((estimate + 250) // 500)
        routes.append((load, clearing, transfer, budget))

    # Regional relief drivers can report to any depot. Check-in is paid
    # before the truck starts running. Call-out fees are flat amounts.
    drivers = []
    for _ in range(n):
        licence = rng.choice((1, 2, 2, 3))
        wage = 5 * (7 + 3 * licence + rng.randrange(5))
        fee = rng.choice((0, 1500, 2500, 4000))
        checkin = rng.choice((5, 10, 15, 20))
        drivers.append((licence, wage, fee, checkin))

    tables = (tuple(trucks), tuple(routes), tuple(drivers), depots)
    edges = ((0, 1, ">=", 0), (0, 2, "<=", 0), (0, 0, "==", 0))

    truck_rate = ("col", 0, 3)
    kg, clearing, transfer, budget = (("col", 1, k) for k in range(4))
    wage, fee, checkin = (("col", 2, k) for k in (1, 2, 3))
    price, loading, travel = (("col", 3, k) for k in (1, 2, 3))
    minutes = ("+", ("+", clearing, transfer), ("+", loading, ("*", 2, travel)))
    running = ("*", minutes, ("+", truck_rate, wage))
    supplies = ("*", kg, price)
    extra_pay = ("+", fee, ("*", checkin, wage))
    margin = ("-", budget, ("+", running, ("+", supplies, extra_pay)))
    return tables, edges, 0, margin
