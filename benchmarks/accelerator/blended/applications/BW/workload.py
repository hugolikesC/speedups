"""Total travel charges in cents for a fleet's long-distance delivery plan.

One truck leaves the depot for each destination along a highway. Destination
x is x equal road segments beyond the first stop. A truck books a secure
rest space at each full day's distance unless it has reached its destination.
Each trip has its own reservation. Longer trips qualify for a booking
fee waiver and some contracts discount additional nights.
The plan includes mileage, a toll bridge and sometimes a second toll tunnel.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    segment = rng.choice((16, 20, 24, 25, 30))
    daily = rng.choice((450, 480, 500, 525, 550, 575))
    # One destination lies exactly a day's travel from the depot.
    start = daily - segment * rng.randint(2, 7)
    km = ("+", start, ("*", segment, "x"))
    mileage = ("*", rng.randint(21, 37), km)

    # Each toll applies from the first destination beyond its crossing.
    crossing = rng.randint(6, 25)
    bridge = ("if", "x", ">=", 0, 1, -crossing, rng.randint(450, 1750), 0)
    tunnel = 0
    if rng.randrange(2):
        beyond = crossing + rng.randint(12, 32)
        tunnel = ("if", "x", ">=", 0, 1, -beyond, rng.randint(650, 2200), 0)
    travel = ("+", mileage, ("+", bridge, tunnel))

    bays = ("*", rng.randint(1400, 3400), "y")
    # y * (y - waiver) is negative only for a short, nonempty booking.
    waiver = rng.randint(3, 5)
    fee = ("if", "y", "<", 1, -waiver, 0, rng.randint(100, 500), 0)
    rebate = 0
    if rng.randrange(2):
        initial = rng.randint(4, 7)
        credit = ("*", rng.randint(125, 350), ("-", "y", initial))
        rebate = ("if", "y", ">", 0, 1, -initial, credit, 0)
    parking = ("+", bays, ("-", fee, rebate))
    return n, segment, start - 1, daily, ("+", travel, parking)


def direct(n, a, b, d, expr):
    """Price each trip separately using kilometres and nights en route."""
    _, (_, mileage, tolls), (_, bays, booking) = expr
    _, bridge, tunnel = tolls
    _, fee, rebate = booking
    per_km, nightly = mileage[1], bays[1]
    crossing, bridge_cost = -bridge[5], bridge[6]
    beyond, tunnel_cost = (-tunnel[5], tunnel[6]) if tunnel else (n, 0)
    waiver, booking_cost = -fee[4], fee[6]
    initial, saving = (-rebate[5], rebate[6][1]) if rebate else (0, 0)

    total = 0
    for x in range(n):
        km = b + 1 + a * x
        days, remainder = divmod(km, d)
        nights = days if remainder else days - 1
        total += per_km * km + nightly * nights
        if x >= crossing:
            total += bridge_cost
        if x >= beyond:
            total += tunnel_cost
        if 0 < nights < waiver:
            total += booking_cost
        if saving and nights > initial:
            total -= (nights - initial) * saving
    return total
