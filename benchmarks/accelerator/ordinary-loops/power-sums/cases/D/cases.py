"""Probe unit strides near both ends of the permitted parameter range.

The integer arithmetic remains valid outside the limit. Those cases check
that a fallback preserves the same first and last samples as the loop.
"""


def raw_moment(start, stop):
    return sum(((x ** 3) ** 2) ** 2 for x in range(start, stop))


def imbalance(start, stop, center):
    balance = 17
    for x in range(start, stop):
        error = x - center
        balance -= (error ** 3) ** 3
    return balance


def spread(start, stop, center):
    total = 0
    for x in range(start, stop, 1):
        squared = x * x - 2 * center * x + center * center
        total += (squared ** 3) ** 2
    return total


def fixed_stop(start):
    return sum(x for x in range(start, 1_000_000_000_000_001))


def fixed_start(stop):
    return sum(x for x in range(-1_000_000_000_000_001, stop))


def cases():
    limit = 10**15
    low = -limit
    return [
        # Slide a 385-sample window by one each time. A positive stop of
        # limit + 1 still samples only legal positions. The negative
        # start is inclusive, so low - 1 immediately samples outside.
        (raw_moment, (limit - 386, limit - 1), {}),
        (raw_moment, (limit - 385, limit), {}),
        (raw_moment, (limit - 384,), {"stop": limit + 1}),
        (raw_moment, (limit - 383, limit + 2), {}),
        (raw_moment, (low + 1, low + 386), {}),
        (raw_moment, (low, low + 385), {}),
        (raw_moment, (), {"stop": low + 384, "start": low - 1}),
        (raw_moment, (low - 2, low + 383), {}),

        # Symmetric ninth powers cancel. Extending by one produces a
        # single unmatched term of opposite sign at the two boundaries.
        (imbalance, (limit - 385, limit, limit - 193), {}),
        (imbalance, (limit - 385, limit + 1), {"center": limit - 193}),
        (imbalance, (low, low + 385, low + 192), {}),
        (imbalance, (low - 1, low + 385, low + 192), {}),

        # Large products cancel before raising the squared distance to
        # the sixth power. Reflected windows have the same exact sum.
        (spread, (limit - 384, limit, limit - 1), {}),
        (spread, (low, low + 384, low), {}),
        (spread, (limit - 1500, limit), {"center": limit - 1}),
        (spread, (low, low + 1500), {"center": low}),

        # Put the over-limit bound in the source itself. Include an
        # empty range and a singleton beside the two longer ranges.
        (fixed_stop, (limit - 384,), {}),
        (fixed_start, (low + 384,), {}),
        (fixed_stop, (), {"start": limit + 1}),
        (fixed_start, (), {"stop": low}),
    ]
