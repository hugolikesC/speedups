"""Parcel rates when depot volume crosses a booking target.

The guard is the depot's daily volume minus its target, in parcels. A shipper
gets a fixed promotional rate when the contract test passes. The standard
rate rises by one cent per parcel per day. Short plans model changes near
opening or closing day. Extended plans stretch these boundaries to test
integer arithmetic, including two consecutive days exactly on target.
"""

from random import Random


def _cross(day, daily_change, margin=0):
    """The depot is on target, or just a parcel away, on the given day."""
    return margin - daily_change * day, daily_change, 0


def _turn(first, last, scale):
    """The margin is scale times (day - first) times (day - last)."""
    return scale * first * last, -scale * (first + last), scale


def _price(batch, growth, ramp, cents, increment):
    """Multiply the shipper's quadratic batch size by its linear unit rate."""
    return (batch * cents,
            growth * cents + batch * increment,
            ramp * cents + growth * increment,
            ramp * increment)


def cases(seed):
    rng = Random(seed)
    early = rng.randint(1, 4)
    remaining = rng.randint(1, 4)
    change = rng.randint(3, 18)
    stretch = rng.randint(10**12 + 2, 10**14)
    limit = 10**15
    plans = (
        (0, _cross(0, change)),
        (1, _cross(0, -change)),
        (7, _cross(1, change)),
        (14, _cross(13, -change)),
        (28, _cross(early, change, 1)),
        (31, _cross(31 - remaining, -change, -1)),
        (60, _turn(early, 60 - remaining, -1)),
        (90, _turn(0, early, 1)),
        (120, _turn(120 - remaining, 120 - remaining, -1)),
        (250, _turn(248, 249, 2)),
        (25_000_002, _turn(25_000_000, 25_000_001, 3)),
        (10**12, _cross(early, -change)),
        (10**12 + 1, _cross(10**12, change, 1)),
        (stretch, _turn(2, stretch - remaining, 1)),
        (limit - 1, _cross(limit - 2, -2)),
        (limit, _turn(2, limit - 1, -1)),
        (limit, _cross(limit, 2)),
    )
    for n, guard in plans:
        batch = rng.randint(40, 240)
        growth = rng.randint(1, 6)
        ramp = rng.randrange(2)
        cents = rng.randint(20, 45)
        rebate = rng.randint(2, 6)
        yes = _price(batch, growth, ramp, cents - rebate, 0)
        no = _price(batch, growth, ramp, cents, 1)
        # Keep the rates fixed to isolate exactly which days include a tie.
        tests = ("<", "<=", "==", "!=", ">=", ">") if n > 1 else ("==",)
        for op in tests:
            yield n, guard, op, yes, no
