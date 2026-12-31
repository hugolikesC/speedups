"""Exact discrete energy for two banks with repeating changes in fade rate."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    warm, wr, cool, cr, energy = state
    period = len(schedule)
    turns, tail = divmod(ticks, period)

    # Straight ramps from the supplied starting values, before any cues.
    twice_area = ticks * (2 * (warm + cool) + (ticks + 1) * (wr + cr))
    warm += ticks * wr
    cool += ticks * cr

    # Each cue contributes directly to the endpoint and the meter. Complete
    # periods have zero net rate change, even with arbitrary starting rates.
    horizon = ticks + tail + 1
    for i in range(period if turns else tail):
        step = schedule[i]
        dw = step[1][-1]
        dc = step[3][-1]
        if dw or dc:
            weight = turns * (period - i)
            area_weight = weight * (horizon - i)
            if i < tail:
                length = tail - i
                wr += dw
                cr += dc
                weight += length
                area_weight += length * (length + 1)
            warm += weight * dw
            cool += weight * dc
            twice_area += area_weight * (dw + dc)

    # One watt held for one tick costs 250 mJ.
    return warm, wr, cool, cr, energy + 125 * twice_area
