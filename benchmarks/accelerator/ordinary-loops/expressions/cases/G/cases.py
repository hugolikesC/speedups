"""Check which version of a running value the next assignment reads."""


def meter_sum(n, start, step):
    total = 0
    reading = start
    for tick in range(n):
        total += reading
        reading += step
    return total


# A spring with unit time steps. Both update orders give bounded motion,
# but the force uses a different position in each simulation.
def move_first(n, offset, speed):
    total = 0
    position = offset
    velocity = speed
    for tick in range(n):
        position += velocity
        velocity -= position
        total += position ** 2
    return total


def push_first(n, offset, speed):
    total = 0
    position = offset
    velocity = speed
    for tick in range(n):
        velocity -= position
        position += velocity
        total += position ** 2
    return total


# A supplier changes the shipment size either after this delivery or
# before dispatch. Count inventory at the end of each day.
def change_tomorrow(n, opening, shipment, change):
    total = 0
    stock = opening
    batch = shipment
    for day in range(n):
        stock += batch
        total += stock
        batch += change
    return total


def change_today(n, opening, shipment, change):
    total = 0
    stock = opening
    batch = shipment
    for day in range(n):
        batch += change
        stock += batch
        total += stock
    return total


# Record available desks before calculating the busiest desk's load.
# If the final desk closes, earlier entries and the zero still matter.
def desk_load(n, staff, leaving, increase, calls, log):
    total = 0
    desks = staff
    departures = leaving
    for shift in range(n):
        desks -= departures
        departures += increase
        log.append(desks)
        total += (calls + desks - 1) // desks
    return total


def cases():
    for steps in (0, 1, 7, 251):
        yield meter_sum, (steps, 12, -3), {}
    for steps, offset, speed in (
        (0, 5, -2), (1, 3, -1), (2, -2, 4), (5, 0, 3), (6, -3, -2),
        (7, 2.5, -0.5), (47, 7, 1), (293, 9, -4),
    ):
        yield move_first, (steps, offset, speed), {}
        yield push_first, (steps, offset, speed), {}
    for days, change in ((0, 3), (1, -2), (4, 0), (7, -1), (97, 2)):
        yield change_tomorrow, (days, 14, 8), {"change": change}
        yield change_today, (days, 14, 8), {"change": change}
    yield desk_load, (0, 0, 0, 0, 12, []), {}
    for shifts in (0, 1, 3, 4):
        yield desk_load, (shifts, 10, 1, 1, 53, []), {}
    yield desk_load, (2, 4, 2, 0, 9), {"log": [6]}
