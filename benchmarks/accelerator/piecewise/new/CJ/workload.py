"""Energy charges for a metered workshop load test."""

from math import isqrt


def generate(seed, n):
    """Build a fixed ramp, a busy window and a volume discount."""
    code = 73 * seed
    first = 91 + code % 53
    slope = 1 + (code // 7) % 4
    quota = 1000 + 250 * ((code // 13) % 13)
    standard = 120 + code % 61
    busy = standard + 45 + code % 23
    rebate = -(10 + code % 11)

    # The middle portion of the test attracts a higher rate.
    start = n // 3
    last = n - 1 - start
    rate = ("if", "<=", 1, -(start + last), start * last, busy, standard)

    # The meter starts at zero. Only watt-hours above the quota earn a rebate.
    consumption = ("+", first, ("*", 2 * slope, "x"))
    closing = ("*", ("+", "x", 1), ("+", first, ("*", slope, "x")))
    crossing = ("-", closing, quota)
    above = ("if", ">=", slope, first - slope, -quota, consumption, crossing)
    eligible = ("if", "<=", slope, first + slope, first - quota, 0, above)
    return n, ("+", ("*", rate, consumption), ("*", rebate, eligible))


def direct(n, expr):
    """Bill successive meter increments, splitting the interval at the quota."""
    _, (_, rate, consumption), (_, rebate, eligible) = expr
    _, _, _, b, c, busy, standard = rate
    width = isqrt(b * b - 4 * c)
    start, last = (-b - width) // 2, (-b + width) // 2
    _, usage, (_, rise, _) = consumption
    quota = -eligible[6][4]

    total = reading = 0
    for x in range(n):
        after = reading + usage
        price = busy if start <= x <= last else standard
        total += price * usage
        if after > quota:
            total += rebate * (usage if reading >= quota else after - quota)
        reading = after
        usage += rise
    return total
