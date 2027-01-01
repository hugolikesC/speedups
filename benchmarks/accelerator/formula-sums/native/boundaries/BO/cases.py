"""Switch handling fees when a packing line passes its slot allowance.

On day x the line fills x + base orders, each needing x + 1 slots against
an allowance of switch + 1. Compare either excess or spare slots across
identical lines. One extra or missing slot can move the switch just past
an integer day. Ordinary quotes use cents. Larger contracts also test the
coefficient limits with opposite fees and credits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    horizon = 10**15
    target = rng.randint(12, 210)
    orders = rng.randint(900, 4200)
    far = rng.randint(10**12, 9 * 10**12)
    late = rng.randint(10**12, horizon // 2)
    radius = rng.randint(12_000_000, 44_000_000)

    fixed, daily = rng.randint(1200, 5600), rng.randint(3, 19)
    quotes = (fixed, daily, 0, 0), (fixed + 750, daily + 2, 1, 0)
    limits = (-10**6,) * 4, (10**6,) * 4

    # Each row gives n, base, switch, signed line count and slot adjustment.
    # The unadjusted roots are -base and switch. For switch zero a spare
    # slot moves the crossing just to the right of the first day.
    schedules = [
        (0, orders, target, 1, 0),
        (target, orders, target, 1, 0),
        (target + 1, orders, target, 1, 0),
        (2, 2 * horizon, 1, -1, 0),
        (2 * radius + 1, radius, radius, -1, 0),
        (10**12, 2 * horizon, 0, 1, -1),
        (horizon, 1, horizon, 2, 0),
    ]
    for adjustment in (-1, 0, 1):
        schedules.extend([
            (target + 17, far, target, 1, adjustment),
            (2 * late, 1, late, -3, adjustment),
            (horizon, 1, horizon - 1, 2, adjustment),
        ])

    for n, base, switch, lines, shift in schedules:
        # Expand lines * (x + base) * (x - switch) + shift.
        guard = (shift - lines * base * switch, lines * (base - switch), lines)
        yes, no = limits if abs(lines) > 1 else quotes
        for op in ("<", "<=", "==", "!=", ">=", ">"):
            yield n, guard, op, yes, no
