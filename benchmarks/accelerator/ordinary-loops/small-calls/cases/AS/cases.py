"""Count simultaneous departures on two timetables, in whole minutes.

Negative times precede the service day. A reverse listing gives the same
departures in descending order. The shorter list, a product of two list
lengths, and a fixed service window give different amounts of work even
with small arguments. An empty outer loop can hide an invalid inner step.
"""


def shared(start, stop, step, other_start, other_stop, other_step):
    first = range(start, stop, step)
    second = range(other_start, other_stop, other_step)
    if len(first) > len(second):
        first, second = second, first
    return sum(minute in second for minute in first)


def pairs(start, stop, step, other_start, other_stop, other_step):
    count = 0
    for arrival in range(start, stop, step):
        for departure in range(other_start, other_stop, other_step):
            if arrival == departure:
                count += 1
    return count


def service_day(gap, offset=0, interval=5):
    shuttle = range(offset, 1440, interval)
    return sum(minute in shuttle for minute in range(0, 1440, gap))


def midnight(start, stop, step=1):
    shuttle = range(-360, 361, 10)
    return sum(minute in shuttle for minute in range(start, stop, step))


def cases():
    origin = 10**12
    late = (origin, origin + 1440, 3, origin + 24, origin - 1, -12)
    empty_then_invalid = (10, 10, 1, 0, 10, 0)
    return [
        # The shorter range has 383, 384 or 385 minutes.
        (shared, (-191, 192, 1, 210, -210, -1), {}),
        (shared, (-216, 216, 1, 192, -192, -1), {}),
        (shared, (250, -151, -1, -192, 193, 1), {}),
        (shared, late, {}),  # Only three lookups after the swap.
        (shared, (1, 20, 3, 20, 0, -3), {}),
        (shared, empty_then_invalid, {}),
        (pairs, empty_then_invalid, {}),
        # Respectively 1 * 383, 16 * 24 and 35 * 11 pairs.
        (pairs, (0, 1, 1, -191, 192, 1), {}),
        (pairs, (0, 48, 3, 47, -1, -2), {}),
        (pairs, (-17, 18, 1, 15, -16, -3), {}),
        (pairs, (-60, 61, 2, 60, -61, -2), {}),
        (pairs, (-192, 193, 1, 3, 3, 2), {}),
        (pairs, (0, 5, 1, 0, 10, 0), {}),
        (service_day, (3,), {}),
        (service_day, (4,), {"offset": 2, "interval": 6}),
        (service_day, (True,), {"interval": 11}),
        (service_day, (3.0,), {}),
        (midnight, (-194, 190), {}),
        (midnight, (190, -195), {"step": -1}),
        (midnight, (origin, origin + 11), {"step": 4}),
    ]
