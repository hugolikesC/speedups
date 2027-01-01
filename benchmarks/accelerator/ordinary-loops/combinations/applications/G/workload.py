"""Budget a festival shuttle service that expands in daily stages.

Coaches and vans run the same number of round trips each day. Both fleets,
the trip count and the one-way route length grow by fixed daily amounts.
Operators charge different cents per vehicle-kilometre. The total covers
both directions, starts at the original schedule and is zero for no days.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    coaches = rng.randint(2, 8)
    vans = rng.randint(1, 6)
    trips = rng.randint(3, 8)
    leg_km = rng.randint(4, 12)
    coach_rate = rng.randint(180, 280)
    van_rate = rng.randint(85, 145)
    extra_coaches = rng.randint(1, 3)
    extra_vans = rng.randint(1, 4)
    extra_trips = rng.randint(1, 3)
    extension_km = rng.randint(1, 2)
    return (
        n, coaches, vans, trips, leg_km, coach_rate, van_rate,
        extra_coaches, extra_vans, extra_trips, extension_km,
    )


def total(
    n, coaches, vans, trips, leg_km, coach_rate, van_rate,
    extra_coaches, extra_vans, extra_trips, extension_km,
):
    cost = 0
    for day in range(n):
        km_per_vehicle = 2 * leg_km * trips
        fleet_rate = coaches * coach_rate + vans * van_rate
        cost += km_per_vehicle * fleet_rate
        coaches += extra_coaches
        vans += extra_vans
        trips += extra_trips
        leg_km += extension_km
    return cost


def check(
    n, coaches, vans, trips, leg_km, coach_rate, van_rate,
    extra_coaches, extra_vans, extra_trips, extension_km,
):
    """Compute four daily bills by vehicle type and sum their cubic sequence."""
    bills = []
    for day in range(4):
        round_km = 2 * (leg_km + day * extension_km)
        coach_trips = (coaches + day * extra_coaches) * (trips + day * extra_trips)
        van_trips = (vans + day * extra_vans) * (trips + day * extra_trips)
        bills.append(round_km * (coach_rate * coach_trips + van_rate * van_trips))

    # For a cubic, the difference of order k at day zero contributes
    # that difference times the binomial coefficient C(n, k + 1).
    result = 0
    weight = n
    for order in range(1, 5):
        result += weight * bills[0]
        bills = [b - a for a, b in zip(bills, bills[1:])]
        weight = weight * (n - order) // (order + 1)
    return result
