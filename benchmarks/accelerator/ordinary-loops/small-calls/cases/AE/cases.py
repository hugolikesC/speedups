"""Test the 384-visit boundary for descending ranges with negative stops.

Small signed endpoints can span hundreds of positions. A large translation
can leave only three. An inner range with step zero raises only if the outer
loop reaches it.
"""


def signed_total(start, stop, step, weight):
    return sum(position * weight + 1 for position in range(start, stop, step))


def depth_cost(stop, *, step=-2):
    cost = 13
    for depth in range(-4, stop, step):
        cost += depth ** 2
    return cost


def corner(row_stop, column_stop, column_step=-1):
    score = 5
    for row in range(-1, row_stop, -1):
        for column in range(-1, column_stop, column_step):
            score += row * column
    return score


def history(rate, /, *, start=1):
    return sum((start - day) * rate for day in range(start, -384, -1))


def cases():
    return [
        # All endpoints have magnitude below 384. The lengths are 383, 384, 385.
        (signed_total, (191, -192, -1, 7), {}),
        (signed_total, (191, -193, -1, 7), {}),
        (signed_total, (191, -194, -1, 7), {}),
        (signed_total, (-1000000003, -1000000011, -3, 2), {}),
        (signed_total, (-6, -2, -1, 10**10), {}),
        (signed_total, (1, -2, 0, 3), {}),
        # Moving the exclusive stop by one crosses a step only every other time.
        (depth_cost, (-770,), {}),
        (depth_cost, (-771,), {}),
        (depth_cost, (-772,), {"step": -2}),
        (depth_cost, (-773,), {"step": -2}),
        (depth_cost, (-9,), {"step": -2.0}),
        # Products of 16 by 24 and 11 by 35 straddle the cutoff.
        (corner, (-17, -25), {}),
        (corner, (-12, -36), {}),
        (corner, (-386, -1), {}),
        (corner, (-1, -3, 0), {}),
        (corner, (-2, -3, 0), {}),
        # The default start and literal stop hide a long range from the caller.
        (history, (2,), {}),
        (history, (2,), {"start": False}),
        (history, (2,), {"start": -1}),
        (history, (), {"rate": 2}),
    ]
