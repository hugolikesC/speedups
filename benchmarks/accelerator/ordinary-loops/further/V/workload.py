"""Sum parking fees in whole dollars across feasible event bookings.

Each booking requests buses and full racks of eight bikes. A rack needs
12 square metres and eight minutes of attendant time. The venue uses this
sum as the numerator of its average fee over equally likely bookings
that fit both the lot and the staffing budget.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    bus_area = rng.randint(48, 65)
    bus_minutes = rng.randint(3, 6)
    bus_fee = rng.randint(28, 45)
    bike_fee = rng.randint(1, 3)

    # Size both budgets for a midrange booking. More buses put pressure
    # on space, while more bike racks put pressure on the attendants.
    buses = (n * rng.randint(51, 65) + 99) // 100
    racks = (h * rng.randint(51, 65) + 99) // 100
    area = buses * bus_area + racks * 12
    minutes = buses * bus_minutes + racks * 8
    return n, h + 1, bus_area, bus_minutes, area, minutes, bus_fee, bike_fee


def total(max_buses, rack_stop, bus_area, bus_minutes, area, minutes, bus_fee, bike_fee):
    fees = 0
    for buses in range(max_buses, 0, -1):
        for racks in range(1, rack_stop):
            if (
                buses * bus_area + racks * 12 <= area
                and buses * bus_minutes + racks * 8 <= minutes
            ):
                fees += buses * bus_fee + racks * 8 * bike_fee
    return fees


def check(max_buses, rack_stop, bus_area, bus_minutes, area, minutes, bus_fee, bike_fee):
    # With the racks committed, every bus count from one to the smaller
    # of the two remaining capacities is feasible, up to the demand cap.
    fees = 0
    for racks in range(1, rack_stop):
        by_space = (area - 12 * racks) // bus_area
        by_time = (minutes - 8 * racks) // bus_minutes
        limit = min(max_buses, by_space, by_time)
        if limit > 0:
            fees += bus_fee * limit * (limit + 1) // 2
            fees += limit * (8 * racks) * bike_fee
    return fees
