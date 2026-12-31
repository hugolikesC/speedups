"""Packing and stage delivery plans for a touring orchestra."""

PACKING = (
    "sum(lot[1] * (lot[2] * pad[1] + lot[3] * pad[2] + pad[3]) "
    "for lot in lots for pad in pads if pad[0] == lot[0])"
)
TRAVEL = (
    "sum(2 * (dock + rowgap * row + baygap * bay) "
    "for row in range(n) for bay in range(row + 1))"
)


def _packing(draw, cases):
    # Split the shipment into positive lot sizes. Cases of one family
    # share a padding plan even when their actual lengths differ.
    minimum = (cases + 11) // 12
    groups = minimum + draw(min(18, cases) - minimum + 1)
    quantities = [1] * groups
    for _ in range(cases - groups):
        quantities[draw(groups)] += 1
    families = 1 + draw(min(groups, 6))
    shapes = ((80, 28), (55, 25), (130, 52), (95, 38), (115, 66), (188, 76))
    lots = []
    for i, quantity in enumerate(quantities):
        code = i if i < families else draw(families)
        length, width = shapes[code]
        lots.append((code, quantity, length + draw(12), width + draw(6)))

    # A plan can include separate cuts for the base, lid and divider.
    pads = []
    for code in range(families):
        for _ in range(1 + draw(3)):
            pads.append((code, 1 + draw(3), 1 + draw(3), 4 + draw(17)))
    return {"lots": tuple(lots), "pads": tuple(pads)}


def _transfers(draw, cases):
    # The first count is at the truck and the last is on stage.
    # An intermediate checkpoint either holds its cases or forwards them.
    d = 2 + draw(4)
    period = 1 + draw(4)
    releases = [1 + draw(min(3, cases))]
    for _ in range(period - 1):
        releases.append(draw(1 + min(3, cases - sum(releases))))
    gates = [draw(period) for _ in range(d - 2)]
    schedule = []
    for phase, batch in enumerate(releases):
        matrix = [[0] * (d + 1) for _ in range(d)]
        matrix[0][0] = matrix[-1][-2] = 1
        matrix[0][-1] = -batch
        matrix[1][-1] = batch
        for j, opening in enumerate(gates, 1):
            target = j + 1 if phase == opening or draw(2) else j
            matrix[target][j] = 1
        schedule.append(tuple(tuple(row) for row in matrix))

    # Keep enough cases at the truck for the entire requested operation.
    volume = sum(releases)
    ticks = draw(min(120, cases // volume * period) + 1)
    turns, tail = divmod(ticks, period)
    needed = turns * volume + sum(releases[:tail])
    state = [cases]
    for _ in range(d - 1):
        waiting = draw(1 + min(5, state[0] - needed))
        state[0] -= waiting
        state.append(waiting)
    return tuple(state), tuple(schedule), ticks


def _circuit(draw, plan):
    # Stop zero is the dock. The cart visits each staging row in order.
    # Side rooms connect to an earlier stop on the way to the main loop.
    n = plan["n"]
    nxt = list(range(1, n + 1)) + [0]
    cost = [12 + draw(15) + (plan["dock"] + 74) // 75]
    for row in range(n):
        cost.append(5 + draw(7) + 3 * (row + 1))
    return_cm = plan["dock"] + (n - 1) * plan["rowgap"]
    cost[-1] += (return_cm + 74) // 75
    for _ in range(draw(22)):
        nxt.append(draw(len(nxt)))
        cost.append(8 + draw(49))
    queries = [(0, n + 1)]
    for _ in range(draw(16)):
        queries.append((draw(len(nxt)), draw(201)))
    return tuple(nxt), tuple(cost), tuple(queries)


def generate(seed, count):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return state * bound >> 64

    jobs = []
    while len(jobs) < count:
        n = 1 + draw(18)
        cases = n * (n + 1) // 2
        plan = {
            "n": n,
            "dock": 300 + draw(3701),
            "rowgap": 100 + draw(101),
            "baygap": 70 + draw(91),
        }
        venue = [
            ("sum", PACKING, _packing(draw, cases)),
            ("ranges", TRAVEL, plan),
            ("step", "", _transfers(draw, cases)),
            ("walk", "", _circuit(draw, plan)),
        ]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            venue[i], venue[j] = venue[j], venue[i]
        jobs.extend(venue[:count - len(jobs)])
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        lots, pads = data["lots"], data["pads"]
        return sum(lot[1] * (lot[2] * pad[1] + lot[3] * pad[2] + pad[3])
                   for lot in lots for pad in pads if pad[0] == lot[0])
    if kind == "ranges":
        n, dock = data["n"], data["dock"]
        rowgap, baygap = data["rowgap"], data["baygap"]
        return sum(2 * (dock + rowgap * row + baygap * bay)
                   for row in range(n) for bay in range(row + 1))
    if kind == "step":
        state, schedule, ticks = data
        for t in range(ticks):
            matrix = schedule[t % len(schedule)]
            state = tuple(sum(a * b for a, b in zip(row, state)) + row[-1]
                          for row in matrix)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        replies = []
        for pos, ticks in queries:
            seconds = 0
            for _ in range(ticks):
                seconds += cost[pos]
                pos = nxt[pos]
            replies.append((pos, seconds))
        return tuple(replies)
    raise ValueError("unknown operation")
