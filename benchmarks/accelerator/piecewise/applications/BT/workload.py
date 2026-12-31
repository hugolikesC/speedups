"""Staffing charges for ticket windows over a single sales session."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    quiet = rng.randint(1, 3)
    busy = quiet + rng.randint(1, 3)
    rush = busy + rng.randint(1, 4)
    daytime = rng.randint(550, 860)
    evening = daytime + rng.randint(80, 210)
    change = (n * rng.randint(58, 83) + 99) // 100

    # The demand score (x+1)(n-x) peaks at the middle slot or slots.
    peak = (n + 1) * (n + 1) // 4
    busy_at = (peak * rng.randint(38, 60) + 99) // 100
    rush_at = (peak * rng.randint(77, 93) + 99) // 100
    lower = ("if", ">=", -1, n - 1, n - busy_at, busy, quiet)
    windows = ("if", ">=", -1, n - 1, n - rush_at, rush, lower)
    fee = ("if", "<", 0, 1, -change, daytime, evening)
    return n, ("*", windows, fee)


def direct(n, expr):
    _, windows, fee = expr
    lower = windows[6]
    span = windows[3]
    rush_at, busy_at = -windows[4], -lower[4]
    rush, busy, quiet = windows[5], lower[5], lower[6]
    change, daytime, evening = -fee[4], fee[5], fee[6]
    total = 0
    for x in range(n):
        pressure = x * (span - x)
        if pressure >= rush_at:
            staffed = rush
        elif pressure >= busy_at:
            staffed = busy
        else:
            staffed = quiet
        total += staffed * (daytime if x < change else evening)
    return total
