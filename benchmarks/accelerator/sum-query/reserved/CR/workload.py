"""Replay rain overrides for daily drip irrigation programmes."""

SOURCE = "sum(((run[3] - run[2]) - (wet[3] - wet[2])) * (bed[2] * bed[3] - audit[1] - audit[2]) * audit[3] for run in runs for wet in overrides if wet[0] == run[0] for bed in beds if bed[1] == run[1] for audit in audits if audit[0] == bed[0] for day in days if day[1] >= wet[1])"


def direct(data):
    runs = data["runs"]
    overrides = data["overrides"]
    beds = data["beds"]
    audits = data["audits"]
    days = data["days"]
    return sum(
        ((run[3] - run[2]) - (wet[3] - wet[2]))
        * (bed[2] * bed[3] - audit[1] - audit[2]) * audit[3]
        for run in runs
        for wet in overrides if wet[0] == run[0]
        for bed in beds if bed[1] == run[1]
        for audit in audits if audit[0] == bed[0]
        for day in days if day[1] >= wet[1]
    )


def generate(seed, n):
    """Create a synthetic nursery plan, equipment survey and weather history."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    state = seed & 0xFFFFFFFF

    def draw(bound):
        nonlocal state
        state = (22695477 * state + 1) & 0xFFFFFFFF
        return (state * bound) >> 32

    circuits = (n + 2) // 3
    runs = []
    overrides = []
    beds = []
    audits = []
    days = []
    for i in range(n):
        # Up to three nonoverlapping daily irrigation windows per circuit.
        slot, circuit = divmod(i, circuits)
        start = 300 + 340 * slot + draw(45)
        duration = 15 + draw(31)
        runs.append((i, circuit, start, start + duration))
        cutoff = 10 + draw(51)
        reduced = draw(duration) if draw(3) else 0
        later = start + draw(duration - reduced + 1)
        overrides.append((i, cutoff, later, later + reduced))

        # Each circuit serves at least one bed. Further beds share valves.
        valve = i if i < circuits else draw(circuits)
        lines = 2 + draw(8)
        outlets = 8 + draw(19)
        beds.append((i, valve, lines, outlets))
        audits.append((i, draw(5), draw(4), 16 + draw(35)))

        # Start the replay panel with wet and dry observations, then sample
        # a mixture of rain amounts and days with no recorded rain.
        if i == 0:
            rain = 60 + draw(90)
        elif i == 1:
            rain = 0
        else:
            rain = draw(121) if draw(3) == 0 else 0
        low = 55 + draw(135)
        days.append((i, rain, low, low + 30 + draw(100)))

    return {
        "runs": tuple(runs),
        "overrides": tuple(overrides),
        "beds": tuple(beds),
        "audits": tuple(audits),
        "days": tuple(days),
    }
