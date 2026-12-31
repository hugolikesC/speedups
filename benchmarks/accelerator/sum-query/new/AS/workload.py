"""Assess reservation gaps in a bank of interchangeable rehearsal rooms."""

SOURCE = "sum(turn[3] * (departure[3] + layout[1] * trial[0] - turn[2]) * (departure[3] + layout[1] * trial[0] - turn[2]) for departure in departures for layout in layouts for trial in trials for turn in turnovers)"


def direct(data):
    departures = data["departures"]
    layouts = data["layouts"]
    trials = data["trials"]
    turnovers = data["turnovers"]
    return sum(
        turn[3]
        * (departure[3] + layout[1] * trial[0] - turn[2])
        * (departure[3] + layout[1] * trial[0] - turn[2])
        for departure in departures
        for layout in layouts
        for trial in trials
        for turn in turnovers
    )


def _sampler(seed, series):
    # Fixed unsigned 32-bit arithmetic and a separate stream for each survey.
    mask = (1 << 32) - 1
    state = ((seed + 0x9E3779B9 * series) & mask) or series

    def draw(bound):
        nonlocal state
        state ^= (state << 13) & mask
        state ^= state >> 17
        state ^= (state << 5) & mask
        return (state * bound) >> 32

    return draw


def _departures(seed, count):
    draw = _sampler(seed, 1)
    offsets = (-600, -300, -180, -60, 0, 0, 0, 30, 60, 90, 120, 180, 300, 480)
    for _ in range(count):
        room = 1 + draw(12)
        end = 9 * 3600 + 900 * draw(48)
        offset = offsets[draw(len(offsets))]
        yield room, end, end + offset, offset


def _layouts(seed, count):
    draw = _sampler(seed, 2)
    for _ in range(count):
        rows, places = 1 + draw(4), 2 + draw(5)
        # A station consists of a chair and music stand. Musicians may
        # have put some stations away before leaving.
        stowed = draw(rows * places + 1)
        yield rows, rows * places - stowed, places, stowed


def _trials(seed, count):
    draw = _sampler(seed, 3)
    for _ in range(count):
        staff = 1 + draw(2)
        stations = 4 + 2 * draw(8)
        seconds = 22 + draw(29) if staff == 1 else 13 + draw(17)
        yield seconds, staff, stations, seconds * stations


def _turnovers(seed, count):
    draw = _sampler(seed, 4)
    for _ in range(count):
        end = 9 * 3600 + 900 * draw(48)
        players = 1 + draw(24)
        gap = 300 * (draw(3) + players // 12)
        yield end, end + gap, gap, players


def generate(seed, n):
    """Build four independent samples without matching by date or room."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 departing parties")
    return {
        "departures": tuple(_departures(seed, n)),
        "layouts": tuple(_layouts(seed, (n + 3) // 4)),
        "trials": tuple(_trials(seed, (n + 7) // 8)),
        "turnovers": tuple(_turnovers(seed, (n + 1) // 2)),
    }
