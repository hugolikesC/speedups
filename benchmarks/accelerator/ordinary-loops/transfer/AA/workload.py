"""Kiln hours across possible mixes of art glass and laboratory glass.

Each batch takes one firing slot. Art glass needs three crew hours and one
hour above the kiln's temperature threshold. Lab glass needs one crew hour
and three hours above that threshold. Full cycle times include cooling.
A planner sums cycle hours over feasible mixes to calculate the mean kiln
occupancy when each mix, including an idle kiln, has equal weight.
"""

from random import Random


def generate(seed, n, h):
    """Offer counts from zero through n-1 and h-1 for the two grades."""
    rng = Random(seed)
    art_max = max(0, n - 1)
    lab_max = max(0, h - 1)
    slots = (art_max + lab_max) * rng.randint(46, 51) // 100
    hot_hours = (art_max + 3 * lab_max) * rng.randint(54, 59) // 100
    crew_hours = (3 * art_max + lab_max) * rng.randint(54, 59) // 100
    art_cycle = rng.randint(5, 8)
    lab_cycle = rng.randint(9, 13)
    return n, h, slots, hot_hours, crew_hours, art_cycle, lab_cycle


def total(art_choices, lab_choices, slots, hot_hours, crew_hours, art_cycle, lab_cycle):
    hours = 0
    for art in range(art_choices):
        for lab in range(lab_choices):
            if (
                art + lab <= slots
                and art + 3 * lab <= hot_hours
                and 3 * art + lab <= crew_hours
            ):
                hours += art * art_cycle + lab * lab_cycle
    return hours


def check(art_choices, lab_choices, slots, hot_hours, crew_hours, art_cycle, lab_cycle):
    # At a fixed batch count, replacing art glass with lab glass saves
    # two crew hours and consumes two more hours at high temperature.
    hours = 0
    for batches in range(slots + 1):
        first_lab = max(0, batches - art_choices + 1, (3 * batches - crew_hours + 1) // 2)
        last_lab = min(batches, lab_choices - 1, (hot_hours - batches) // 2)
        if first_lab <= last_lab:
            mixes = last_lab - first_lab + 1
            labs = mixes * (first_lab + last_lab) // 2
            arts = mixes * batches - labs
            hours += arts * art_cycle + labs * lab_cycle
    return hours
