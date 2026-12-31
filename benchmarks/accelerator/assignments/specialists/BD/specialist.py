"""Exact dispatch and occupancy totals for two alternating supply waves."""


def advance(state, ticks):
    loading, staged, first, second, shipped, minutes = state
    if ticks == 0:
        return tuple(state)
    if ticks == 1:
        return (staged, first, second, first,
                shipped + loading, minutes + 15 * (loading + staged))

    departed = loading + staged + ((ticks - 2) // 2) * (first + second)
    if ticks & 1:
        departed += first
        first, second = second, first

    # Each staged batch becomes the next loading batch. Shifting the sum
    # by one slot removes the original load and includes the final one.
    minutes += 15 * (2 * departed - loading + first)
    return first, second, first, second, shipped + departed, minutes
