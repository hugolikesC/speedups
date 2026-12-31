"""Planning and inspection jobs for museum display cases."""

SPACE = (
    "sum(mount[1] * bay[1] * (bay[2] - bay[3] - mount[2] - mount[3]) "
    "for mount in mounts for bay in bays if bay[0] >= mount[0])"
)
READINGS = (
    "sum(settle + 2 * pace * (right - left) "
    "for right in range(n) for left in range(right))"
)


def _space(draw):
    # Required height, copies, base width, total side clearance.
    mounts = tuple((25 * draw(8, 42), draw(1, 6), draw(95, 430), draw(30, 80))
                   for _ in range(draw(1, 18)))
    # Clear height, quantity, internal width, width reserved for fittings.
    bays = tuple((25 * draw(12, 40), draw(1, 5), draw(600, 1800), draw(25, 80))
                 for _ in range(draw(1, 18)))
    return "sum", SPACE, {"mounts": mounts, "bays": bays}


def _readings(draw):
    # Recheck the left case after measuring its partner.
    return "ranges", READINGS, {"n": draw(0, 18), "settle": draw(30, 360),
                                "pace": draw(2, 30)}


def _exposure(draw):
    # Shared lamp reading followed by cumulative lux-hours for each shelf.
    shelves = draw(1, 4)
    state = (draw(130, 260),) + tuple(draw(0, 5000) for _ in range(shelves))
    program = []
    for _ in range(draw(1, 4)):
        rows = [(1,) + (0,) * shelves + (-draw(0, 1),)]
        for i in range(shelves):
            hours = draw(0, 10)
            ambient = draw(0, 40)
            carry = tuple(int(i == j) for j in range(shelves))
            rows.append((hours,) + carry + (ambient,))
        program.append(tuple(rows))
    return "step", "", (state, tuple(program), draw(0, 120))


def _rounds(draw):
    # Assign cases to inspection routes, then visit each route in floor order.
    size = draw(2, 40)
    routes = draw(1, min(4, size // 2))
    order = list(range(size))
    for i in range(size - 1, 0, -1):
        j = draw(0, i)
        order[i], order[j] = order[j], order[i]
    nxt = [0] * size
    for route in range(routes):
        chain = sorted(order[route::routes])
        for i, target in enumerate(chain):
            nxt[chain[i - 1]] = target
    pace = draw(2, 8)
    costs = tuple(draw(20, 150) + pace * abs(i - dest) for i, dest in enumerate(nxt))
    queries = tuple((draw(0, size - 1), draw(0, 200)) for _ in range(draw(1, 16)))
    return "walk", "", (tuple(nxt), costs, queries)


def generate(seed, count):
    """Emit shuffled sets of four plus a varying extra job in each group."""
    state = (1 + seed % 2147483646) * 48271**2 % 2147483647

    def draw(low, high):
        nonlocal state
        state = state * 48271 % 2147483647
        return low + state * (high - low + 1) // 2147483647

    jobs = []
    operations = (_space, _readings, _exposure, _rounds)
    while len(jobs) < count:
        pending = list(operations)
        while pending and len(jobs) < count:
            job = pending.pop(draw(0, len(pending) - 1))
            jobs.append(job(draw))
        if len(jobs) < count:
            jobs.append(operations[draw(0, 3)](draw))
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        mounts = data["mounts"]
        bays = data["bays"]
        return sum(mount[1] * bay[1] * (bay[2] - bay[3] - mount[2] - mount[3])
                   for mount in mounts for bay in bays if bay[0] >= mount[0])
    if kind == "ranges":
        n = data["n"]
        settle = data["settle"]
        pace = data["pace"]
        return sum(settle + 2 * pace * (right - left)
                   for right in range(n) for left in range(right))
    if kind == "step":
        state, program, ticks = data
        for tick in range(ticks):
            updated = []
            for row in program[tick % len(program)]:
                value = row[-1]
                for j, old in enumerate(state):
                    value += row[j] * old
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, costs, queries = data
        answers = []
        for start, ticks in queries:
            here = start
            seconds = 0
            for _ in range(ticks):
                seconds += costs[here]
                here = nxt[here]
            answers.append((here, seconds))
        return tuple(answers)
    raise ValueError("unknown job")
