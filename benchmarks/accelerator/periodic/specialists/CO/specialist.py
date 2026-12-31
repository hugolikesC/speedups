"""Exact playback jumps using sums of within-cadence refresh counts."""


def advance(state, schedule, ticks):
    """Return the four playback fields after any number of video frames."""
    if not ticks:
        return state

    frame, refresh, subtitle, error = state
    first = schedule[0]
    frame_ticks = first[2][0]
    refresh_ticks = first[3][1]
    next_subtitle = frame * frame_ticks + first[2][-1]
    if ticks == 1:
        return (frame + 1, refresh + first[1][-1], next_subtitle,
                error + refresh * refresh_ticks - subtitle)

    period = len(schedule)
    cycles, tail = divmod(ticks, period)
    # Sum the refresh counts at frame starts, before including each hold.
    # A zero remainder selects the boundary before the first hold.
    holds = area = 0
    for i, step in enumerate(schedule):
        if i == tail:
            tail_holds, tail_area = holds, area
        area += holds
        holds += step[1][-1]

    # A complete cycle contributes its index once per frame in the period.
    # The tail adds the number of completed cycles once per remaining frame.
    cycle_indices = cycles * (ticks - period + tail) // 2
    refresh_sum = ticks * refresh + cycles * area + tail_area + cycle_indices * holds

    # The given subtitle is consumed once. The remaining samples start at
    # next_subtitle and end one frame before the returned timestamp.
    last = next_subtitle + (ticks - 1) * frame_ticks
    subtitle_sum = subtitle + (ticks - 1) * (next_subtitle + last - frame_ticks) // 2
    return (frame + ticks, refresh + cycles * holds + tail_holds, last,
            error + refresh_ticks * refresh_sum - subtitle_sum)
