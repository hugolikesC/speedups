"""Advance a fixed playback marker timeline using its frame boundaries."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)

    screen_in, screen_out, cue, ideal, _ = state
    shift = 5 * (ticks // 2)
    if ticks & 1:
        start, end = screen_out + shift, screen_in + shift + 5
    else:
        start, end = screen_in + shift, screen_out + shift

    # Each frame starts where the preceding one ended.
    cue += 800 * (end - screen_out)
    ideal += 2000 * ticks
    return start, end, cue, ideal, cue - ideal
