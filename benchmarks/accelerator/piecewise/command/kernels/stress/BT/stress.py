"""Equal endpoint tests can conceal a full interval of opposite decisions."""


def cases():
    # A three-slot booking with credits on arrival and departure.
    # x(x-2) is negative at the only interior slot.
    booking = ("if", "<", 1, -2, 0, 19, -3)

    # Reverse the sign of a symmetric load halfway through a cycle.
    # The midpoint is unpaired. Its load exceeds a signed 32-bit integer.
    last = 131072
    load = ("*", "x", ("-", last, "x"))
    direction = ("if", "<", 0, 2, -last, -1, 1)
    cycle = ("if", ">", -1, last, 0, ("*", direction, load), -13)

    # Opposite guards identify the same two endpoints. The magnitude of
    # the linear coefficient is exactly one less than the allowed maximum.
    n = 10**15
    a = n + 1
    b = -a * (n - 1)
    power = ("+", "x", 1)
    for _ in range(3):
        power = ("*", power, power)
    factor = ("if", "==", a, b, 0, -7, 5)
    amount = ("if", "!=", -a, -b, 0, ("-", 4, "x"), power)
    weighted = ("*", factor, amount)

    # Charge for turning equipment on and off, credit warmup and cooldown,
    # then apply a signed tariff. The inner test has roots 1 and end-1,
    # precisely the endpoints left after the first decision.
    end = 10**12
    quarter = end // 4
    rate = ("if", "<", 1, -end, 3 * quarter**2, -2, 3)
    flow = ("*", "x", ("-", ("*", 1000000, 1000000), "x"))
    running = ("if", ">=", 1, -end, end - 1, -11, ("*", rate, flow))
    tariff = ("if", "<=", -1, end, 0, 23, running)

    return (
        ("booking", 3, booking),
        ("cycle", last + 1, cycle),
        ("weighted", n, weighted),
        ("tariff", end + 1, tariff),
    )
