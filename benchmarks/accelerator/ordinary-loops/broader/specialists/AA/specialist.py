"""Count simultaneous shuttle departures without listing either timetable.

Starting at the later first departure, find how many trips on that route
bring it into step with the other. The two routes then coincide once per
least common multiple of their intervals, up to the exclusive end minute.
"""

from math import gcd


def total(minutes, first_a, interval_a, first_b, interval_b):
    if interval_a <= 0 or interval_b <= 0:
        # Preserve range's zero-step error. Opposite directions occupy
        # disjoint sides of the end minute. Reflect two descending routes.
        a = range(first_a, minutes, interval_a)
        b = range(first_b, minutes, interval_b)
        if a.step > 0 or b.step > 0:
            return 0
        minutes, first_a, first_b = -minutes, -first_a, -first_b
        interval_a, interval_b = -interval_a, -interval_b

    if first_a < first_b:
        first_a, first_b = first_b, first_a
        interval_a, interval_b = interval_b, interval_a
    if first_a >= minutes:
        return 0

    common = gcd(interval_a, interval_b)
    cycle = interval_b // common
    offset = (first_b - first_a) % interval_b
    if offset:
        if offset % common:
            return 0
        # In units of the common divisor, one A step is invertible
        # modulo the number of A departures per repeating cycle.
        inverse = pow(interval_a // common, -1, cycle)
        trips = (offset // common * inverse) % cycle
        first_a += trips * interval_a
        if first_a >= minutes:
            return 0

    return 1 + (minutes - 1 - first_a) // (cycle * interval_a)
