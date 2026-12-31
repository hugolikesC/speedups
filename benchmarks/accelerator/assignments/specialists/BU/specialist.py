"""Advance the outer sheet numbers for a fixed booklet section size."""


def advance(state, ticks):
    """Return every field after exactly ticks section changes."""
    if ticks == 0:
        return tuple(state)
    sheets = state[1]
    shift = ticks * sheets
    last = state[2] + 4 * shift
    first = last - 4 * sheets + 1
    return state[0] + shift, sheets, last, first, first + 1, last - 1
