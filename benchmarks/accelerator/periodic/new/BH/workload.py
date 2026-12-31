"""Winding commands for pairs of spare thread spools in a sewing workshop."""

from itertools import cycle


def _layer(turns, increase):
    return (
        (1, 0, 0, 0, 0, increase),
        (0, 1, 0, 0, 0, turns),
        (turns, 0, 1, 0, 0, 0),
        (0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 1, 0),
    )


def _finish(turns, fresh):
    rate, wraps, feed = fresh
    return (
        (0, 0, 0, 0, 0, rate),
        (0, 0, 0, 0, 0, wraps),
        (0, 0, 0, 0, 0, feed),
        (0, 1, 0, 1, 0, turns),
        (turns, 0, 1, 0, 1, 0),
    )


def generate(seed, ticks):
    """Alternate a shallow spool and a deeper spool with different core sizes."""
    code = 2 * seed if seed >= 0 else -2 * seed - 1

    def choose(size):
        # Fixed integer selection makes the winding recipe reproducible.
        nonlocal code
        code, choice = divmod(65_537 * code + 97_409, size)
        return choice

    def fresh(rate):
        wraps = 2 + choose(4)
        return rate, wraps, wraps * rate

    shallow = fresh(210 + choose(31))
    deep = fresh(260 + choose(36))
    narrow = 38 + choose(9)
    wide = 52 + choose(13)
    schedule = (
        _layer(narrow, 12 + choose(4)),
        _layer(narrow - 1, 12 + choose(4)),
        _finish(narrow - 3, deep),
        _layer(wide, 9 + choose(5)),
        _layer(wide - 1, 9 + choose(5)),
        _layer(wide - 2, 9 + choose(5)),
        _finish(wide - 4, shallow),
    )
    previous_turns = 300 + choose(1601)
    previous_feed = previous_turns * (245 + choose(72))
    return shallow + (previous_turns, previous_feed), schedule, ticks


def direct(state, schedule, ticks):
    """Execute the winding commands with integer turns and feed motor pulses."""
    if not ticks:
        return state
    rate, turns, pulses, finished_turns, finished_pulses = state
    program = cycle(
        (s[1][-1], s[0][-1], None) if s[0][0] else
        (s[3][-1], 0, (s[0][-1], s[1][-1], s[2][-1]))
        for s in schedule
    )
    for _ in range(ticks):
        rotations, increase, fresh = next(program)
        turns += rotations
        pulses += rotations * rate
        if fresh is None:
            rate += increase
        else:
            finished_turns += turns
            finished_pulses += pulses
            rate, turns, pulses = fresh
    return rate, turns, pulses, finished_turns, finished_pulses
