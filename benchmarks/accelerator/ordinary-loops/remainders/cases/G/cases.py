"""Descending routes can skip labels while a load changes once per visit.

Reversing the labels alone changes which load reaches each position.
An update may happen before charging or only on selected stops.
"""


def slot_sum(n, phase, period):
    return sum((phase - i) % period for i in range(n))


def shelf_cost(top, stop, stride, initial, change, width):
    """The starting load belongs to the first shelf, even for a long stride."""
    total = 0
    load = initial
    for shelf in range(top, stop, stride):
        total += load * (shelf % width)
        load += change
    return total


def carousel(top, stop, start, turn, slots):
    """Rotate before each pickup and charge for the resulting slot."""
    total = 0
    position = start
    for level in range(top, stop, -3):
        position -= turn
        total += level * (position % slots)
    return total


def pickups(top, stop, first, extra, period, width):
    """Only selected stops advance the pickup size."""
    total = 0
    size = first
    for label in range(top, stop, -2):
        if label % period < width:
            total += size
            size += extra
    return total


def pack_log(largest, smallest, initial, log):
    """Preserve the partial log if the next packing size is zero."""
    total = 0
    stock = initial
    for capacity in range(largest, smallest, -1):
        loose = stock % capacity
        log.append(loose)
        total += loose
        stock -= 1
    return total


def cases():
    yield slot_sum, (0, 4, 0), {}
    yield slot_sum, (9, -3, 7), {}
    yield slot_sum, (511, 1, 8), {}
    yield shelf_cost, (2, 2, -1, 3, 2, 0), {}
    yield shelf_cost, (3, 2, -5, 4, 7, 5), {}
    yield shelf_cost, (30, -6, -4, 22, -2, 9), {}
    yield shelf_cost, (31, -6, -4, 22, -2), {"width": 9}
    yield shelf_cost, (16, -12, -3, 1, 3, -5), {}
    yield shelf_cost, (6, -1, -1, 2.5, 1, 4), {}
    yield shelf_cost, (7, 1, 0, 3, 2, 8), {}
    yield shelf_cost, (981, -4, -2, 5, 2, 13), {}
    yield carousel, (1, 0, 2, 3, 7), {}
    yield carousel, (42, -8, -3, 2, 8), {}
    yield carousel, (17, -7, 4, -5, 6), {}
    yield carousel, (4, 17, 0, 1, 0), {}
    yield carousel, (4, 3, 0, 1, 0), {}
    yield carousel, (970, -401, 2, 4, 17), {}
    yield pickups, (22, -4, 1, 2, 6, 0), {}
    yield pickups, (22, -4, 1, 2, 6, 6), {}
    yield pickups, (21, -4, 3, 5, 6, 3), {}
    yield pickups, (1013, 0, 1, 1, 7), {"width": 4}
    yield pack_log, (8, 0, 27, []), {}
    yield pack_log, (5, -2, 12), {"log": [7]}
    yield pack_log, (0, 0, 15, []), {}
