"""Count repeats printed through the last cutoff of each press layout."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    small, wide, labels, feed, waste = state
    periods, end = divmod(ticks, len(schedule))

    # Read the last full sheet in chronological order, rotated to end
    # at the requested boundary. For a short job read its prefix alone.
    # A missing cutoff leaves opening stock in the queue and prints zero.
    cut_s, cut_w = -small, -wide
    small_run = wide_run = schedule[0]
    added_s = added_w = strips = 0
    if periods:
        for run in schedule[end:]:
            if run[0][0]:
                cut_w, wide_run = added_w, run
            else:
                cut_s, small_run = added_s, run
            added_s += run[0][-1]
            added_w += run[1][-1]
            strips += run[3][-1]
        suffix_s, suffix_w, suffix_strips = added_s, added_w, strips

    for run in schedule[:end]:
        if run[0][0]:
            cut_w, wide_run = added_w, run
        else:
            cut_s, small_run = added_s, run
        added_s += run[0][-1]
        added_w += run[1][-1]
        strips += run[3][-1]

    # The prefix equals the whole sheet minus its suffix. Subtracting
    # the final queues from all available stock cancels one sheet sum.
    printed_s = small + cut_s
    printed_w = wide + cut_w
    if periods:
        printed_s += periods * added_s - suffix_s
        printed_w += periods * added_w - suffix_w
        strips += periods * strips - suffix_strips

    return (
        added_s - cut_s,
        added_w - cut_w,
        labels + small_run[2][0] * printed_s + wide_run[2][1] * printed_w,
        feed + strips + small_run[3][0] * printed_s + wide_run[3][1] * printed_w,
        waste + strips + small_run[4][0] * printed_s + wide_run[4][1] * printed_w,
    )
