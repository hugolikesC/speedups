"""Exact final coordinates and stock totals for a uniform model staircase."""


def advance(state, ticks):
    station, height, tread_depth, rise, post_stock, side_trim = state
    run = ticks * tread_depth
    climb = ticks * rise
    # Each rise is already present when the two posts for its step are cut.
    return (
        station + run,
        height + climb,
        tread_depth,
        rise,
        post_stock + ticks * (2 * height + climb + rise),
        side_trim + 2 * (run + climb),
    )
