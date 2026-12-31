"""Group conveyor inspections by camera setting and sum whole tray circuits."""

from itertools import accumulate


def advance(state, schedule, ticks):
    """Return all five final loads and both image totals without replay."""
    if not ticks:
        return state
    a, b, c, d, e, top, side = state
    period = len(schedule)
    complete, tail = divmod(ticks, period)

    if period == 5 or ticks <= period:
        # Each setting sees just one tray per camera, even on repeat visits
        # when there are five settings. Side sees the tray that top will
        # see three moves later.
        view = (a, e, d, c, b, a, e, d, c)
        for j, step in enumerate(schedule):
            count = complete + (j < tail)
            if not count:
                break
            above, profile = step[5], step[6]
            top += count * (above[0] * view[j] + above[7])
            side += count * (profile[2] * view[j + 3] + profile[7])
    else:
        # Successive visits to one setting are separated by 'period' moves.
        # Each pair of offsets selects the starting top and side trays of
        # a setting in that visit order. The schedule has 3, 4 or 6 settings.
        if period == 3:
            order = (a, c, e, b, d)
            offsets = ((0, 1), (2, 3), (4, 0))
        elif period == 4:
            order = (a, b, c, d, e)
            offsets = ((0, 2), (4, 1), (3, 0), (2, 4))
        else:
            order = (a, e, d, c, b)
            offsets = ((0, 3), (1, 4), (2, 0), (3, 1), (4, 2), (0, 3))

        prefix = tuple(accumulate(order * 2, initial=0))
        circuits, partial = divmod(complete, 5)
        base = circuits * prefix[5]
        for j, (i, k) in enumerate(offsets):
            extra = j < tail
            count = complete + extra
            width = partial + extra
            top_load = base + prefix[i + width] - prefix[i]
            side_load = base + prefix[k + width] - prefix[k]
            above, profile = schedule[j][5], schedule[j][6]
            top += above[0] * top_load + above[7] * count
            side += profile[2] * side_load + profile[7] * count

    _, rotation = divmod(ticks, 5)
    cut = 5 - rotation
    return state[cut:5] + state[:cut] + (top, side)
