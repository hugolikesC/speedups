"""Count coincident cues by examining at most one joint period."""

from math import lcm


def total(light_start, light_stop, light_step, cut_start, cut_stop, cut_step):
    """Both tracks descend. The shared beat window excludes its lower end."""
    high = min(light_start, cut_start)
    low = max(light_stop, cut_stop)
    if high <= low:
        return 0

    # With equal spacing the two tracks either agree throughout or never meet.
    if light_step == cut_step:
        if (light_start - cut_start) % light_step:
            return 0
        return 1 + (high - low - 1) // -light_step

    # Round down to the first light cue at or below the shared upper bound.
    first = high - (high - light_start) % (-light_step)
    period = lcm(light_step, cut_step)
    # A match repeats exactly every joint period. This search inspects at
    # most eight light cues, even if the two phases are incompatible.
    for beat in range(first, max(low, first - period), light_step):
        if (beat - cut_start) % cut_step == 0:
            return 1 + (beat - low - 1) // period
    return 0
