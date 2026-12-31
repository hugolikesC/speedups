"""Lay out a model staircase and total the stock for posts and side trim."""

NAMES = ("station", "height", "tread_depth", "rise", "post_stock", "side_trim")
SOURCE = (
    "station, height = station + tread_depth, height + rise\n"
    "post_stock += 2 * height\n"
    "side_trim += 2 * (tread_depth + rise)"
)


def generate(seed):
    """Select drawing coordinates and dimensions in whole millimetres."""
    station = 5 * ((13 * seed + 7) % 81 - 40)
    height = 5 * ((7 * seed + 1) % 13)
    tread_depth = 60 + 5 * ((5 * seed + 2) % 17)
    rise = 15 + (11 * seed + 4) % 23
    return station, height, tread_depth, rise, 0, 0


def direct(state, ticks):
    station, height, tread_depth, rise, post_stock, side_trim = state
    for _ in range(ticks):
        station, height = station + tread_depth, height + rise
        post_stock += 2 * height
        side_trim += 2 * (tread_depth + rise)
    return station, height, tread_depth, rise, post_stock, side_trim
