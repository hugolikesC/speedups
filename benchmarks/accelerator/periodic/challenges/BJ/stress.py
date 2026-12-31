"""Small affine schedules in which one running total feeds another."""


def _lag(increment):
    return ((1, 0, 0, increment), (1, 1, 0, 0), (0, 1, 1, 0))


def cases():
    start = (-3, 7, -11)
    yield "lagged", start, (_lag(4),), 2

    # Encode the freshly incremented values explicitly in the lower rows.
    inclusive = ((1, 0, 0, 4), (1, 1, 0, 4), (1, 1, 1, 4))
    yield "inclusive", start, (inclusive,), 2

    # The input returns to zero every three ticks, but its running sums grow.
    yield "balanced", (0, 0, 0), (_lag(7), _lag(-10), _lag(3)), 254

    # The last step clears two registers while reading the old subtotal.
    close = ((0, 0, 0, 0), (0, 0, 0, 0), (0, 1, 1, 0))
    yield "closing", (3, -5, 13), (_lag(2), _lag(-1), close), 30

    alternating = (
        (-1, 0, 0, 0, 0),
        (1, 1, 0, 0, 0),
        (0, 1, 1, 0, 0),
        (0, 0, 1, 1, 0),
    )
    yield "alternating", (1, 0, 0, 0), (alternating,), 127

    # The accumulator chain runs from the final coordinate toward the first.
    # Stop immediately before the balancing entry at the end of the schedule.
    calendar = tuple(((1, 1, 0, 0), (0, 1, 1, 0), (0, 0, 1, amount))
                     for amount in (*range(1, 16), -120))
    yield "calendar", (0, 0, 0), calendar, 15

    combined = (
        (1, 0, 0, 0, 0, 3),
        (0, 1, 0, 0, 0, -2),
        (1, 0, 1, 0, 0, 0),
        (0, 1, 0, 1, 0, 0),
        (0, 0, 2, 3, 1, 0),
    )
    yield "cancel", (5, -1, 7, -2, 11), (combined,), 42

    # The first register adds -100. Each later one adds -100 times its predecessor.
    tower = tuple(tuple(1 if k == i else -100 if k + 1 == i else 0 for k in range(16))
                  + (-100 if i == 0 else 0,) for i in range(16))
    yield "tower", (0,) * 16, (tower,), 255
