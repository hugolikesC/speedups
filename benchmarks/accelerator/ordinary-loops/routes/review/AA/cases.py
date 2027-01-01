"""Check signed schedule intersections at the last tick.

A descending range ends on its last reachable tick, which can lie several
units above its excluded stop. Reversing a schedule preserves its phase.
Empty schedules leave an initial balance unchanged, but Python still builds
both ranges and rejects noninteger endpoints or a zero step.
"""


def common(start, stop, step, origin, limit, stride):
    left = range(start, stop, step)
    right = range(origin, limit, stride)
    return sum(tick in right for tick in left)


def shorter(start, stop, step, origin, limit, stride):
    left = range(start, stop, step)
    right = range(origin, limit, stride)
    if len(right) < len(left):
        left, right = right, left
    return sum(1 for tick in left if tick in right)


def balance(start, stop, step, origin, limit, stride):
    left = range(start, stop, step)
    right = range(origin, limit, stride)
    score = -7
    for tick in left:
        score += tick in right
    return score


def reflected(start, stop, step, origin, limit, stride):
    left = range(start, stop, step)
    right = range(origin, limit, stride)
    return sum(-tick in right for tick in left)


def cases():
    return [
        # The same 601 ticks in reverse, then a one-tick phase difference.
        (common, (1801, -1200, -5, -1199, 1802, 5), {}),
        (common, (1801, -1200, -5, -1200, 1802, 5), {}),
        # Only -1199 can be shared. Move the exclusive stop onto it.
        (common, (1801, -1200, -5, -4199, -1198, 3), {}),
        (common, (1801, -1200, -5, -4199, -1199, 3), {}),
        # Same negative window with and without the length-based swap.
        (shorter, (-18, -3421, -5, -3420, -1200, 4), {}),
        (shorter, (-3420, -1200, 4, -18, -3421, -5), {}),
        (balance, (-7, -5010, -8, -3, -5200, -12), {}),
        (balance, (-1501, -1, 3), dict(origin=-4, limit=-3, stride=7)),
        # Equal bounds and steps pointing away from a negative stop.
        (balance, (8, -1600, -2, -80, -80, -1), {}),
        (shorter, (-2500, -1, 3, -20, -500, 4), {}),
        (common, (-20, -5, -1, -5, -32, -3), {}),
        (balance, (-2, -16, -3, -14, -15, -9), {}),
        # An empty first range cannot suppress a construction error.
        (common, (-5, -9, 1, 0, -4.0, -1), {}),
        (shorter, (-5, -5, -1, -10, -2, 0), {}),
        (balance, (-2.5, -900, -1, -20, 0, 1), {}),
        # Reflection changes the values, unlike reversing iteration order.
        (reflected, (-1, -1201, -2, 1, 1200, 2), {}),
    ]
