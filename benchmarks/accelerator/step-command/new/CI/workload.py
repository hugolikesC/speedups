"""Count fabric squares and shared edges as a two-colour quilt grows."""

from itertools import cycle


def _strip(across, light):
    # Across selects the old width. A vertical strip uses the old height.
    down = 1 - across
    dark = 1 - light
    return (
        (1, 0, 0, 0, 0, down),
        (0, 1, 0, 0, 0, across),
        (across * light, down * light, 1, 0, 0, 0),
        (across * dark, down * dark, 0, 1, 0, 0),
        (2 * across, 2 * down, 0, 0, 1, -1),
    )


def generate(seed, ticks):
    width = 3 + (seed & 7)
    light_rows = 1 + ((seed >> 3) & 3)
    dark_rows = 1 + ((seed >> 5) & 3)
    height = light_rows + dark_rows
    joints = width * (height - 1) + height * (width - 1)
    state = (width, height, width * light_rows, width * dark_rows, joints)

    # Begin on either a row or a column. Each colour covers adjacent sides.
    across = 1 - ((seed >> 7) & 1)
    light = 1 - ((seed >> 8) & 1)
    schedule = (
        _strip(across, light),
        _strip(1 - across, light),
        _strip(across, 1 - light),
        _strip(1 - across, 1 - light),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    width, height, light, dark, joints = state
    strips = tuple((step[1][-1], step[2][0] + step[2][1]) for step in schedule)
    for _, (across, pale) in zip(range(ticks), cycle(strips)):
        if across:
            length = width
            height += 1
        else:
            length = height
            width += 1
        if pale:
            light += length
        else:
            dark += length
        joints += 2 * length - 1
    return width, height, light, dark, joints
