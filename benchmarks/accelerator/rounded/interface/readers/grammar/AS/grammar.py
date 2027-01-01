"""Move each final coefficient one unit across the inclusive limit."""


def examples():
    # The same rounded quantity expressed in two different units.
    y = "((3*x-4)//7)"
    z = "((6*x-8)//14)"
    # Each pair isolates one coefficient in the reader's output order.
    # The other terms stay strictly inside the allowed range.
    bodies = (
        f"{y} + 1000**2 + extra",
        f"{y} - 1000000000000000*x + (999999999000000-extra)*x",
        f"500000*{y} + (500000+extra)*{z}",
        f"{y} - (1000*x)**2 - extra*x*x",
        f"(625*x + 800*{y})**2 + extra*x*{z}",
        f"-(1000*{y})**2 - extra*{z}**2",
        f"{y} + (100*x)**3 + extra*x**3",
        f"-333333*(x+{y})**3 - (1+extra)*x**2*{z}",
        f"333333*(x+{y})**3 + (1+extra)*x*{z}**2",
        f"(-100*{y})**3 - extra*{z}**3",
    )
    pairs = [
        (f"sum({body} for x in range(n))", {"n": 37, "extra": extra})
        for body in bodies for extra in (0, 1)
    ]

    # Cancel two large schedules in every slot. Even an empty interval
    # must satisfy the coefficient limit before the sum is computed.
    basis = (f"(1+x+{y}+x**2+x*{y}+{y}**2"
             f"+x**3+x**2*{y}+x*{y}**2+{y}**3)")
    source = f"sum(gross*{basis} - rebate*{basis} for x in range(n))"
    for rate in (1000000, 1000001, -1000000, -1000001):
        pairs.append((source, {"n": 0, "gross": 10**14, "rebate": 10**14-rate}))
    return tuple(pairs)
