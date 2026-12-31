"""Staircase colour changes and stitch budgets for a flat-knit shawl."""


def generate(seed, ticks):
    """Return the live widths, cumulative stitch counts and pattern repeat."""
    cursor = seed & 0xFFFFFFFF

    def pick(count):
        nonlocal cursor
        cursor = (22695477 * cursor + 1) & 0xFFFFFFFF
        return (cursor * count) >> 32

    ridges = 3 + pick(3)
    jump = 1 + pick(ridges - 1)
    widen = pick(ridges - 1)
    narrow = widen + 1 + pick(ridges - widen - 1)
    left, stripe, right = 8 + pick(25), 2 + pick(6), 8 + pick(25)
    foundation = 2 * (1 + pick(5))
    state = (left, stripe, right, left * foundation, stripe * foundation, right * foundation)

    # A ridge consists of one shaping row and one plain row coming back.
    # Widths follow the needle direction. The three yarn totals never swap.
    plain = (
        (0, 0, 1, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0, 0),
        (0, 1, 0, 0, 1, 0, 0),
        (1, 0, 0, 0, 0, 1, 0),
    )
    schedule = []
    for ridge in range(ridges):
        # Moving the two colour boundaries on different ridges produces
        # the wide tread and the narrower connecting part of the stripe.
        take_right = jump if ridge == widen else 0
        give_left = jump if ridge == narrow else 0
        dl, ds, dr = 1 + give_left, take_right - give_left, 1 - take_right
        shaping = (
            (0, 0, 1, 0, 0, 0, dr),
            (0, 1, 0, 0, 0, 0, ds),
            (1, 0, 0, 0, 0, 0, dl),
            (1, 0, 0, 1, 0, 0, dl),
            (0, 1, 0, 0, 1, 0, ds),
            (0, 0, 1, 0, 0, 1, dr),
        )
        schedule.extend((shaping, plain))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Work one row at a time and charge the stitches just formed."""
    near, stripe, far, left_total, stripe_total, right_total = state
    period = len(schedule)
    for t in range(ticks):
        step = schedule[t % period]
        near, stripe, far = far + step[0][6], stripe + step[1][6], near + step[2][6]
        stripe_total += stripe
        if step[3][0]:
            left_total += far
            right_total += near
        else:
            left_total += near
            right_total += far
    return near, stripe, far, left_total, stripe_total, right_total
