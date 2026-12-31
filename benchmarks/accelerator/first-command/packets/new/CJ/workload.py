"""Work estimates for the night grooming desk at a ski area."""


SNOW = (
    "sum((trail[1] * trail[2] - trail[3]) * (storm[0] + storm[1] - storm[2] - storm[3]) "
    "for trail in trails for storm in storms if storm[0] >= trail[0])"
)
WEDGE = (
    "sum(setup + row * haul + band * side + lift * climb "
    "for row in range(n) for band in range(row + 1) for lift in range(band + 1))"
)


def _snow(draw):
    # Trigger depth in mm, length and width in m, excluded square metres.
    trails = []
    for _ in range(draw(1, 18)):
        length = draw(140, 1800)
        width = draw(3, 14)
        excluded = draw(0, min(300, length * width // 5))
        trails.append((10 * draw(2, 9), length, width, excluded))
    # Snow depth at dispatch, later snowfall, settlement and thaw in mm.
    storms = []
    for _ in range(draw(1, 18)):
        depth = 5 * draw(1, 30)
        storms.append((depth, draw(0, 40), draw(0, depth // 4), draw(0, depth // 6)))
    return "sum", SNOW, {"trails": tuple(trails), "storms": tuple(storms)}


def _wedge(draw):
    # Each successive row gains one band. Each band gains one snow lift.
    return "ranges", WEDGE, {
        "n": draw(0, 18), "setup": draw(14, 55), "haul": draw(2, 8),
        "side": draw(1, 5), "climb": draw(1, 7),
    }


def _lanes(draw):
    # Position along the field, travel direction, lateral offset. The
    # longer reports also accumulate square metres and millilitres of fuel.
    length = draw(80, 620)
    blade = draw(3, 5)
    sense = 1 if draw(0, 1) else -1
    d = draw(3, 5)
    state = (0 if sense == 1 else length, sense, draw(0, 6), 0, 0)[:d]
    schedule = []
    for _ in range(draw(1, 4)):
        width = blade - draw(0, 1)
        fuel = length * draw(3, 8) + draw(80, 300)
        # The uphill pass uses one extra millilitre per metre and the
        # downhill pass saves the same amount relative to level ground.
        rows = (
            (1, length, 0, 0, 0),
            (0, -1, 0, 0, 0),
            (0, 0, 1, 0, 0),
            (0, 0, 0, 1, 0),
            (0, length, 0, 0, 1),
        )
        offsets = (0, 0, width, length * width, fuel)
        schedule.append(tuple(rows[i][:d] + (offsets[i],) for i in range(d)))
    return "step", "", (state, tuple(schedule), draw(0, 120))


def _circuits(draw):
    # Consecutive station pairs are opposite directions on one section.
    # At each end the groomer turns onto the parallel return track.
    sections = draw(1, 20)
    nxt, seconds = [], []
    start = 0
    while start < sections:
        end = min(sections, start + draw(2, 8))
        for k in range(start, end):
            duration = draw(80, 290)
            slope = draw(-28, 28)
            nxt.append(2 * k + 1 if k == end - 1 else 2 * k + 2)
            nxt.append(2 * k if k == start else 2 * k - 1)
            seconds.append(duration + slope + (25 if k == end - 1 else 0))
            seconds.append(duration - slope + (25 if k == start else 0))
        start = end
    queries = tuple((draw(0, len(nxt) - 1), draw(0, 200)) for _ in range(draw(1, 16)))
    return "walk", "", (tuple(nxt), tuple(seconds), queries)


def generate(seed, count):
    state = 1 + (seed * 65537 + 7919) % 2147483646

    def draw(low, high):
        nonlocal state
        state = state * 16807 % 2147483647
        return low + state % (high - low + 1)

    builders = (_snow, _wedge, _lanes, _circuits)
    jobs = []
    for i in range(count):
        phase = i % 5
        if phase == 0:
            remaining = list(builders)
        # A complete set starts every five positions. The fifth job
        # adds an extra estimate for a randomly selected part of the plan.
        if phase == 4:
            builder = builders[draw(0, 3)]
        else:
            builder = remaining.pop(draw(0, len(remaining) - 1))
        jobs.append(builder(draw))
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        trails, storms = data["trails"], data["storms"]
        return sum((trail[1] * trail[2] - trail[3]) * (storm[0] + storm[1] - storm[2] - storm[3])
                   for trail in trails for storm in storms if storm[0] >= trail[0])
    if kind == "ranges":
        n, setup = data["n"], data["setup"]
        haul, side, climb = data["haul"], data["side"], data["climb"]
        return sum(setup + row * haul + band * side + lift * climb
                   for row in range(n) for band in range(row + 1) for lift in range(band + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            following = []
            for row in matrix:
                value = row[-1]
                for i, old in enumerate(state):
                    value += row[i] * old
                following.append(value)
            state = tuple(following)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, ticks in queries:
            elapsed = 0
            location = start
            for _ in range(ticks):
                elapsed += cost[location]
                location = nxt[location]
            answers.append((location, elapsed))
        return tuple(answers)
    raise ValueError("Unknown grooming calculation")
