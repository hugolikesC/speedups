"""Exact advancement for the alternating feed trays and three folding stages."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)
    lanes, incoming, following, sleeves, hem, banding, finished, idle = state
    if ticks == 1:
        return (lanes, following, incoming, incoming, sleeves, hem,
                finished + banding, idle + 3 * lanes - sleeves - hem - banding)
    if ticks == 2:
        used = 2 * (sleeves + hem) + banding + incoming
        return (lanes, incoming, following, following, incoming, sleeves,
                finished + banding + hem, idle + 6 * lanes - used)

    # Departures begin with banding, hem, sleeves, then alternate by tray.
    pairs = (ticks - 3) // 2
    done = banding + hem + sleeves + pairs * (incoming + following)
    if ticks & 1:
        incoming, following = following, incoming
    else:
        done += incoming

    # Occupied slots equal three per departure plus the change in work
    # already done on rows in transit. The new hem and banding counts
    # equal the next and second tray counts respectively.
    idle += 3 * (lanes * ticks - done) + hem + 2 * banding - incoming - 2 * following
    return (lanes, incoming, following, following, incoming, following,
            finished + done, idle)
