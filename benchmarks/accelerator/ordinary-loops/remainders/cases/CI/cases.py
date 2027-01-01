"""Scheduled work can leave a list changed even if the charge is zero.

A missed guard can consume a spare part or record a visit too early.
A failed update must leave all earlier changes visible to the caller.
"""


def service_cost(n, offset, period, fee):
    return sum(fee for day in range(n) if (day + offset) % period == 0)


def logged_cost(n, offset, period, fee, visits):
    """Record each visit before adding the fee, including free visits."""
    total = 0
    for day in range(n):
        if (day + offset) % period == 0:
            visits.append(day)
            total += fee
    return total


def parts_cost(n, period, cutoff, prices):
    """A selected shift consumes the top spare even if its price is missing."""
    return sum(prices.pop() for shift in range(n)
               if (2 * shift - 1) % period <= cutoff)


def queue_cost(n, period, staffed, queues):
    """Arrivals see the queue left by earlier visits to the same station."""
    total = 0
    for tick in range(n):
        station = (tick + 1) % period
        if station < staffed:
            queues[station] += 1
            total += queues[station]
    return total


def inspection_count(n, period, requests):
    """A scheduled inspection needs no request. Other days use one flag."""
    total = 0
    for day in range(n):
        if (day + 1) % period == 0 or requests.pop():
            total += 1
    return total


def cases():
    yield service_cost, (0, 1, 0, 3), {}
    yield service_cost, (1, 0, 7, 2), {}
    yield service_cost, (17, -3, 5), {"fee": 4}
    yield service_cost, (480, -2, 19, 7), {}

    yield logged_cost, (0, 1, 0, 3, [5]), {}
    yield logged_cost, (1, 0, 0, 3, [5]), {}
    yield logged_cost, (3, 1, 7, None, []), {}
    yield logged_cost, (4, 1, 4, None, [-1]), {}
    yield logged_cost, (17, -3, 5, 4), {"visits": [-2]}
    yield logged_cost, (480, -2, 19, 0, []), {}

    yield parts_cost, (9, 4, 0, []), {}
    yield parts_cost, (6, 4, 1, [9, 8, 7, 6]), {}
    yield parts_cost, (6, 4, 1, [8, 7]), {}
    yield parts_cost, (6, 4, 1, [9, None, 7]), {}
    yield parts_cost, (3, -4, -2, [6, 3, 2.5]), {}
    yield parts_cost, (500, 29, 0), {"prices": list(range(22))}

    yield queue_cost, (9, 3, 0, []), {}
    yield queue_cost, (5, 3, 2, [2, 3]), {}
    yield queue_cost, (5, 3, 3, [2, 3]), {}
    yield queue_cost, (5, 3, 3, [2, 3, None]), {}
    yield queue_cost, (540, 4, 2), {"queues": [0, 2]}

    yield inspection_count, (5, 1, []), {}
    yield inspection_count, (1, 0, [True]), {}
    yield inspection_count, (4, 2, [False, True, False]), {}
    yield inspection_count, (6, 2, [False, True]), {}
