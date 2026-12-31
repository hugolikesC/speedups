"""Accumulate subtitle timing error at the start of each displayed video frame."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Choose a playback cadence, aligned starting point and subtitle delay."""
    draw = Random(seed).getrandbits
    # Source frames per second, display refreshes per second, refreshes held
    # per frame. Each pattern covers equal elapsed time on the two clocks.
    profiles = (
        (24, 60, (2, 3)),
        (25, 60, (2, 3, 2, 2, 3)),
        (24, 90, (4, 3, 4, 4)),
        (30, 75, (3, 2)),
    )
    fps, hz, holds = profiles[draw(2)]
    if draw(1):
        holds = holds[::-1]
    frame_ticks = 90000 // fps
    refresh_ticks = 90000 // hz
    delay = (draw(7) - 64) * 90
    periods = 1 + draw(5)
    frame = periods * len(holds)
    refresh = periods * sum(holds)
    state = (frame, refresh, frame * frame_ticks + delay, 0)

    schedule = tuple(
        (
            (1, 0, 0, 0, 1),
            (0, 1, 0, 0, hold),
            (frame_ticks, 0, 0, 0, frame_ticks + delay),
            (0, refresh_ticks, -1, 1, 0),
        )
        for hold in holds
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Play successive frames using the fixed clock rates of this schedule."""
    if not ticks:
        return state
    frame, refresh, subtitle, error = state
    frame_ticks, _, _, _, next_bias = schedule[0][2]
    refresh_ticks = schedule[0][3][1]
    holds = tuple(step[1][-1] for step in schedule)
    for hold in islice(cycle(holds), ticks):
        error += refresh * refresh_ticks - subtitle
        subtitle = frame * frame_ticks + next_bias
        frame += 1
        refresh += hold
    return frame, refresh, subtitle, error
