"""Exact shelf counts and washer charges for the two-basket roster."""


def solve(state, schedule, ticks):
    if ticks == 0:
        return state

    # Leave a nonempty prefix at the end, including on an exact multiple.
    whole, last = divmod(ticks - 1, len(schedule))
    dirty_r, dirty_t = state[2], state[3]
    queued = water = 0
    for i, step in enumerate(schedule):
        charge = step[7]
        queued += dirty_r + dirty_t
        water += charge[8] + charge[2] * dirty_r + charge[3] * dirty_t

        # All mugs off the shelf now belong either to the dirty queue
        # or to this interval's drying basket. Only the last split matters.
        dirty_r -= step[0][8]
        dirty_t -= step[1][8]
        if i == last:
            away_r, away_t = dirty_r, dirty_t
            prefix_queue, prefix_water = queued, water
            if not whole:
                break
        if charge[2]:
            dirty_r = 0
        elif charge[3]:
            dirty_t = 0

    if whole:
        # Every later roster starts with this same regular carry and
        # no tall carry. Its first wash consumes the entire difference.
        delta = dirty_r - state[2]
        prefix_queue += whole * (queued + delta)
        prefix_water += whole * (water + schedule[0][7][2] * delta)
        if last == 0:
            away_r += delta

    clean_r = state[0] + state[2] + state[4] - away_r
    clean_t = state[1] + state[3] + state[5] - away_t
    final = schedule[last][7]
    rack_r = away_r if final[2] else 0
    rack_t = away_t if final[3] else 0
    return (clean_r, clean_t, away_r - rack_r, away_t - rack_t, rack_r, rack_t,
            state[6] + 15 * prefix_queue, state[7] + prefix_water)
