"""Test whether a loop shortcut confuses outer and inner names.

A generator's first iterable uses the caller's bindings. Later iterables
and membership tests see the generator's own targets. A shadowed builtin
can thus be an ordinary integer, an invalid callable or an unbound local.
"""


def meetings(n):
    arrivals = range(0, n, 1)
    departures = range(n, 0, -3)
    return sum(1 for day in arrivals if day in departures)


def iterable_name(n):
    arrivals = range(0, n, 1)
    departures = range(n, 0, -3)
    return sum(arrivals in departures for arrivals in arrivals)


def container_name(n):
    arrivals = range(0, n, 1)
    departures = range(n, 0, -3)
    return sum(departures in departures for departures in arrivals)


def shadowed_length(n, len):
    arrivals = range(0, n, 1)
    departures = range(n, 0, -3)
    if len(arrivals) > len(departures):
        arrivals, departures = departures, arrivals
    return sum(day in departures for day in arrivals)


def shadowed_sum(n, sum):
    return sum(day * 2 for day in range(n))


def sum_target(n):
    return sum(sum * 2 for sum in range(n))


def range_target(n):
    return sum(range + 1 for range in range(n))


def outer_range_target(n):
    return sum(range + slot for range in range(n) for slot in range(2))


def inner_range_target(n):
    return sum(slot + range for slot in range(n) for range in range(2))


def triangular(n):
    return sum(n + slot for n in range(n) for slot in range(n))


def replace_start(start, stop):
    result = 0
    for start in range(start, stop, -2):
        result += start * start
    return result


def local_range(n):
    result = 0
    for range in range(n):
        result += range
    return result


def cases():
    return (
        (meetings, (711,), {}),
        (meetings, (3,), {}),
        (iterable_name, (711,), {}),
        (container_name, (0,), {}),
        (container_name, (711,), {}),
        (shadowed_length, (700,), {"len": 1}),
        (shadowed_sum, (662, 0), {}),
        (shadowed_sum, (0,), {"sum": 5}),
        (sum_target, (813,), {}),
        (range_target, (700,), {}),
        (outer_range_target, (690,), {}),
        (outer_range_target, (0,), {}),
        (inner_range_target, (611,), {}),
        (triangular, (32,), {}),
        (replace_start, (1197, -3), {}),
        (local_range, (600,), {}),
    )
