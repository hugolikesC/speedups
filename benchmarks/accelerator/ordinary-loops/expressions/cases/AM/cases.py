"""Check when a running balance feeds back into later steps or charges."""


def scheduled_units(n, first, step):
    """Independent increments give a simple control."""
    total = 0
    units = first
    for _ in range(n):
        total += units
        units += step
    return total


def spring_offset(n, launch_speed):
    """The new displacement determines the next restoring impulse."""
    total = 0
    speed = launch_speed
    for _ in range(n):
        total += speed
        speed -= total
    return total


def tracking_error(n, start, target, drift):
    """Correct the position using accumulated error before taking a reading."""
    total = 0
    position = start
    goal = target
    for _ in range(n):
        position += total
        total += goal - position
        goal += drift
    return total


def queue_depth(n, first, step):
    """Clear half the previous queue before adding each day's arrivals."""
    total = 0
    arrivals = first
    for _ in range(n):
        total += arrivals - total // 2
        arrivals += step
    return total


def filled_bins(n, first, step, limit):
    """Only the part of the next shipment that still fits can be stored."""
    total = 0
    shipment = first
    for _ in range(n):
        if shipment <= limit - total:
            total += shipment
        else:
            total += limit - total
        shipment += step
    return total


def retired_stations(n, first, step, stations, log):
    """Retire one station per full sweep of the stations online that round."""
    total = 0
    demand = first
    for _ in range(n):
        sweeps = demand // (stations - total)
        total += sweeps
        log.append(sweeps)
        demand += step
    return total


def cases():
    yield scheduled_units, (0, 12, 1), {}
    yield scheduled_units, (1, -3, 1), {}
    yield scheduled_units, (211, 2), {"step": 3}
    yield spring_offset, (2, 8), {}
    yield spring_offset, (53, -7), {}
    yield spring_offset, (121, 2.5), {}
    yield tracking_error, (1, 8, 10, 1), {}
    yield tracking_error, (29, 8, 10), {"drift": -1}
    yield tracking_error, (199, 7, 7, 2), {}
    yield queue_depth, (3, 1, 1), {}
    yield queue_depth, (47, 50, -1), {}
    yield queue_depth, (229, 0, 2), {}
    yield filled_bins, (4, 2, 1, 14), {}
    yield filled_bins, (5, 2, 1, 15), {}
    yield filled_bins, (77, 9, 0), {"limit": 0}
    yield retired_stations, (0, 4, 0, 0, []), {}
    yield retired_stations, (3, 4, 0, 4, []), {}
    yield retired_stations, (4, 4, 0, 4), {"log": []}
    yield retired_stations, (6, 8, 1, 10, [1]), {}
