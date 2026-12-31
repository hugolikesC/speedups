"""Loaded grain shuttles and empty railcar returns at two elevators."""

from itertools import cycle, islice


def _exchange(origin, km):
    # The last column is the constant offset. Only the two train movements
    # contribute distance independently of how many cars are in each block.
    rows = [[0] * 9 for _ in range(8)]
    for i in range(8):
        rows[i][i] = 1
    rows[origin], rows[2] = rows[2], rows[origin]
    rows[3][origin] = 1
    rows[4][2] = 1
    rows[5][origin] = km
    rows[6][2] = km
    rows[7][8] = 2 * km
    return tuple(map(tuple, rows))


def generate(seed, ticks):
    """Select a schedule and starting ledger independently of the horizon."""
    # A fixed stride spreads adjacent seeds across a catalogue of block
    # sizes, distances and service patterns. All choices use integer digits.
    code = seed * 9_873_521
    code, pattern = divmod(code, 4)
    code, east = divmod(code, 16)
    code, west = divmod(code, 16)
    code, port = divmod(code, 16)
    code, near = divmod(code, 32)
    _, far = divmod(code, 64)
    east, west, port = 30 + east, 46 + west, 62 + port
    near, far = 26 + near, 60 + far

    # The opening east exchange is already on the books. The cars now at
    # port arrived loaded, and the cars now at the east elevator ran empty.
    state = (east, west, port, port, east, port * near, east * near, 2 * near)
    routes = (_exchange(0, near), _exchange(1, far))
    roster = (
        (1, 0, 1, 1, 0),
        (1, 1, 0, 0, 1, 0),
        (0, 1, 0, 0, 1, 1, 0),
        (1, 0, 0, 1, 0, 1, 1, 1),
    )[pattern]
    return state, tuple(routes[site] for site in roster), ticks


def direct(state, schedule, ticks):
    """Advance one actual pair of trains per iteration."""
    if not ticks:
        return state
    east, west, port, loads, empties, loaded_km, empty_km, train_km = state
    # East receives the port block exactly when its row reads column two.
    # The empty distance row always multiplies that block by the trip length.
    runs = ((step[0][2], step[6][2], step[7][-1]) for step in schedule)
    for from_east, km, pair_km in islice(cycle(runs), ticks):
        if from_east:
            train, east = east, port
        else:
            train, west = west, port
        loads += train
        empties += port
        loaded_km += train * km
        empty_km += port * km
        train_km += pair_km
        port = train
    return east, west, port, loads, empties, loaded_km, empty_km, train_km
