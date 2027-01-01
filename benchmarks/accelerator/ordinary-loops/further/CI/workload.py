"""Billable energy for a fabric cutter and its attachment station.

A cut panel needs vacuum support until it is attached to a backing roll.
The ready counter leads the attached counter during that part of each
cycle. Both phases are in milliseconds. The drive load rises slightly as
the roll fills. Each one-second power sample in milliwatts contributes
the same number of millijoules to the bill.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cut_ms = rng.randint(2100, 3300)
    hold_ms = rng.randint(2100, 3300)
    cycle_ms = cut_ms + hold_ms
    # The first sample falls somewhere within the first cut.
    attached_phase = rng.randrange(cut_ms)
    ready_phase = attached_phase + hold_ms
    free_mw = rng.randint(45000, 85000)
    holding_mw = free_mw + rng.randint(19000, 37000)
    rise = rng.randint(1, 3)
    return n, cycle_ms, ready_phase, attached_phase, free_mw, holding_mw, rise


def total(seconds, cycle_ms, ready_phase, attached_phase, free_mw, holding_mw, rise):
    energy = 0
    for second in range(seconds):
        if (
            (1000 * second + ready_phase) // cycle_ms
            > (1000 * second + attached_phase) // cycle_ms
        ):
            energy += holding_mw + rise * second
        else:
            energy += free_mw + rise * second
    return energy


def check(seconds, cycle_ms, ready_phase, attached_phase, free_mw, holding_mw, rise):
    # Count the whole-second samples in each vacuum interval. A sample
    # at the instant of attachment already belongs to the next cut.
    held = 0
    duration = ready_phase - attached_phase
    for start in range(cycle_ms - ready_phase, 1000 * seconds, cycle_ms):
        first = (start + 999) // 1000
        stop = min(seconds, (start + duration + 999) // 1000)
        held += stop - first
    drive = seconds * free_mw + rise * seconds * (seconds - 1) // 2
    return drive + held * (holding_mw - free_mw)
