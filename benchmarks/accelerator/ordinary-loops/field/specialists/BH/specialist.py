"""Count occupied seat pairs by shifting one occupancy bit per byte.

A shift by one row aligns vertical neighbours. A shift by one seat also
counts false horizontal pairs across row breaks. Pair the last seat of
each row with the first of the next to subtract exactly those matches.
A short last row contributes only its actual seats. Each remaining pair
counts twice because both occupants report it.
"""


def total(seats, seats_per_row):
    n = len(seats)
    if n < 2:
        return 0

    width = seats_per_row
    data = bytes(seats)
    occupied = int.from_bytes(data, "little")
    consecutive = (occupied & (occupied >> 8)).bit_count()
    if width == 1 or width >= n:
        # A single column or a single row has only consecutive neighbours.
        return 2 * consecutive

    vertical = (occupied & (occupied >> (8 * width))).bit_count()
    ends = int.from_bytes(data[width - 1 : n - 1 : width], "little")
    starts = int.from_bytes(data[width::width], "little")
    across_breaks = (ends & starts).bit_count()
    return 2 * (consecutive - across_breaks + vertical)
