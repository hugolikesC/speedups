"""Plan case storage and recording cables for a touring orchestra.

Row x holds x+1 instrument positions. Each has one case backstage.
"""


from random import Random as _Random


def _storage(seed):
    rng = _Random(2 * seed)
    # Main room capacity in cases, check time and one-way walk in seconds.
    return rng.randint(12, 120), rng.randint(6, 20), rng.randint(18, 95)


def curve(seed, n):
    """Count crew seconds for check-in and individual trips to the annex."""
    capacity, check, walk = _storage(seed)
    row = ("+", "x", 1)
    # Twice the cumulative counts before and after this row are
    # x*x+x and x*x+3*x+2. Only one row can straddle the capacity.
    offset = 2 - 2 * capacity
    twice_excess = ("+", ("*", "x", ("+", "x", 3)), offset)
    partial = ("*", walk, twice_excess)
    whole = ("*", 2 * walk, row)
    trips = ("if", "<=", 1, 3, offset, 0,
             ("if", ">=", 1, 1, -2 * capacity, whole, partial))
    return n, ("+", ("*", check, row), trips)


def curve_direct(seed, n):
    """Fill the main room first. A runner returns after each annex drop."""
    free, check, walk = _storage(seed)
    seconds = 0
    for x in range(n):
        cases = x + 1
        seconds += check * cases
        if cases > free:
            seconds += (cases - free) * 2 * walk
            free = 0
        else:
            free -= cases
    return seconds


def _recording(seed):
    rng = _Random(2 * seed + 1)
    # Microphones per position, ambient microphones per row and
    # channels per cable. The first run and row spacing are in cm.
    return (rng.randint(1, 3), rng.randint(1, 2), rng.choice((6, 8, 12, 16)),
            rng.randint(600, 2500), rng.randint(105, 195))


def rounded(seed, n):
    """Total multicore audio cable in cm from the recording desk to each row."""
    mics, ambient, channels, first, spacing = _recording(seed)
    # Each cable terminates at one row. Round its microphone count up
    # to whole cables, each of length first + spacing*x.
    b = mics + ambient + channels - 1
    c = (0, 0, first, 0, spacing, 0, 0, 0, 0, 0)
    return n, mics, b, channels, c


def rounded_direct(seed, n):
    """Use a separate cable for any channels left over in each row."""
    mics, ambient, channels, run, spacing = _recording(seed)
    length = 0
    for x in range(n):
        cables, leftover = divmod(mics * (x + 1) + ambient, channels)
        if leftover:
            cables += 1
        length += run * cables
        run += spacing
    return length
