"""Count simultaneous stage cues using the drift per spotlight cycle.

The wash starts in its first cycle, so every nonnegative beat with that
phase is a wash cue, up to the exclusive stop. The spotlight starts at
a nonnegative beat and its gap either equals the wash gap or is one less.
"""


def total(wash_start, wash_stop, wash_gap, spot_start, spot_stop, spot_gap):
    phase = (spot_start - wash_start) % wash_gap
    if spot_gap == wash_gap:
        # A fixed phase difference means all accents match or none do.
        if phase:
            return 0
        first = spot_start
        period = spot_gap
    else:
        # Each accent moves back one beat within the wash cycle. It
        # takes phase steps to align, then wash_gap steps to align again.
        first = spot_start + phase * spot_gap
        period = wash_gap * spot_gap

    stop = min(wash_stop, spot_stop)
    if first >= stop:
        return 0
    return 1 + (stop - 1 - first) // period
