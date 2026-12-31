"""Mechanical effort counters for a repeating exercise bike console trace."""

from random import Random


def _minute(change, load):
    # Linear cadence during the minute gives start RPM + end RPM half-turns.
    slope = 2 * load
    bias = change * load
    return (
        (1, 0, 0, 0, 0, change),
        (2, 1, 0, 0, 0, change),
        (slope, 0, 1, 0, 0, bias),
        (slope, 0, 0, 0, 0, bias),
        (slope, 0, 0, 1, 0, bias),
    )


def generate(seed, ticks):
    """Start after two steady minutes and repeat a six-minute programme."""
    rng = Random(seed)
    rpm = 56 + rng.getrandbits(4)
    easy = 25 + rng.getrandbits(3)
    rise = 7 + rng.getrandbits(2)
    burst = 19 + rng.getrandbits(2)
    climb = easy + 20 + rng.getrandbits(3)
    one_minute = 2 * rpm * easy
    state = (rpm, 4 * rpm, 2 * one_minute, one_minute, 2 * one_minute)

    # End cadence above the initial RPM and joules per half-turn.
    targets = ((rise, easy + 9), (burst, climb), (3, easy + 2),
               (rise + 3, climb + 5), (burst + 4, easy + 10), (0, easy))
    previous = 0
    schedule = []
    for target, load in targets:
        schedule.append(_minute(target - previous, load))
        previous = target
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Replay each minute, updating totals and the two-minute display."""
    if not ticks:
        return state
    rpm, turns, work, last, recent = state
    # The work coefficient is exactly twice the load per half-turn.
    plan = tuple((step[0][-1], step[3][0] // 2) for step in schedule)
    rounds, tail = divmod(ticks, len(plan))
    for index in range(rounds + (tail != 0)):
        for change, load in (plan if index < rounds else plan[:tail]):
            finish = rpm + change
            half_turns = rpm + finish
            energy = half_turns * load
            turns += half_turns
            work += energy
            recent = last + energy
            last = energy
            rpm = finish
    return rpm, turns, work, last, recent
