"""Estimate fan energy for a batch of ceramic pieces in a drying cabinet."""

from random import Random


SOURCE = "sum(controller + (gentle if curve*x*x + slope*x + wet_gap > 0 else (main_fan if curve*x*x + slope*x + dry_gap > 0 else idle)) + (exhaust if arch*x*x + span*x + vent_gap >= 0 else 0) for x in range(n))"


def _program(seed):
    """Select three percentage thresholds followed by five power readings."""
    rng = Random(0 if seed is None else seed)
    return (
        rng.randint(58, 78), rng.randint(4, 14), rng.randint(12, 22),
        rng.randint(6, 12), rng.randint(12, 25), rng.randint(38, 75),
        rng.randint(3, 8), rng.randint(65, 150),
    )


def generate(seed, n):
    if not 0 <= n <= 10**15:
        raise ValueError("unsupported drying duration")
    wet, dry, vent, controller, gentle, main_fan, idle, exhaust = _program(seed)
    square = n * n
    # A strict integer comparison to a fractional threshold uses its floor.
    # The inclusive exhaust comparison needs the ceiling instead.
    return {
        "n": n,
        "controller": controller,
        "gentle": gentle,
        "main_fan": main_fan,
        "idle": idle,
        "exhaust": exhaust,
        "curve": 1,
        "slope": -2 * n,
        "wet_gap": square - wet * square // 100,
        "dry_gap": square - dry * square // 100,
        "arch": -1,
        "span": n,
        "vent_gap": -((vent * square + 99) // 100),
    }


def direct(params):
    n = params["n"]
    controller = params["controller"]
    gentle = params["gentle"]
    main_fan = params["main_fan"]
    idle = params["idle"]
    exhaust = params["exhaust"]
    curve = params["curve"]
    slope = params["slope"]
    wet_gap = params["wet_gap"]
    dry_gap = params["dry_gap"]
    arch = params["arch"]
    span = params["span"]
    vent_gap = params["vent_gap"]
    return sum(
        controller
        + (gentle if curve*x*x + slope*x + wet_gap > 0
           else (main_fan if curve*x*x + slope*x + dry_gap > 0 else idle))
        + (exhaust if arch*x*x + span*x + vent_gap >= 0 else 0)
        for x in range(n)
    )
