"""A wholesale bakery's morning dispatch sheets."""

MASS = (
    "sum((line[1] * pack[1] + line[2]) * pack[2] + line[1] * pack[3] + line[3] "
    "for line in orders for pack in packs if pack[0] == line[0])"
)
TRAY_TIME = "sum((trays + i) * (drive + j * drift) for i in range(n) for j in range(i + 1))"


def _shuffle(values, draw):
    for i in range(len(values) - 1, 0, -1):
        j = draw(i + 1)
        values[i], values[j] = values[j], values[i]


def _orders(draw, stops, trays):
    # Product code, units per tray, unit mass and empty tray mass in grams.
    code = 1000 + draw(8900)
    packs = []
    for k in range(1 + draw(18)):
        units, grams = ((24, 60), (16, 95), (12, 120), (8, 450), (6, 710), (4, 850))[draw(6)]
        packs.append((code + k, units, grams + 5 * draw(6), 500 + 50 * draw(10)))

    orders = []
    for i in range(stops):
        product, units, _, _ = packs[draw(len(packs))]
        full = trays + i
        loose = draw(units)
        wrapping = full * (4 + draw(8)) + (10 + draw(16) if loose else 0)
        orders.append((product, full, loose, wrapping))
    _shuffle(orders, draw)
    return {"orders": tuple(orders), "packs": tuple(packs)}


def _inventory(draw, issued):
    # Start with clean trays followed by the last several outbound batches,
    # youngest first. Only the oldest batch comes back on each morning.
    d = 2 + draw(4)
    cycle = (issued,) + tuple(max(1, issued * (75 + draw(51)) // 100)
                              for _ in range(draw(4)))
    out = tuple(max(1, issued * (75 + draw(51)) // 100) for _ in range(d - 1))
    pool = d * max(cycle + out) + draw(25)
    state = (pool - sum(out),) + out
    ageing = tuple(
        tuple(1 if col == row - 1 else 0 for col in range(d + 1))
        for row in range(2, d)
    )
    schedule = []
    for quantity in cycle:
        clean = (1,) + (0,) * (d - 2) + (1, -quantity)
        fresh = (0,) * d + (quantity,)
        schedule.append((clean, fresh) + ageing)
    return state, tuple(schedule), draw(121)


def _rounds(draw, stops, drive, drift):
    # Site zero is the depot. Optional loading bays feed the recurring
    # route once. Departure costs are deviations from the plan in seconds.
    sites = list(range(1, stops + 1))
    _shuffle(sites, draw)
    route = [0] + sites
    size = len(route) + draw(4)
    nxt = [0] * size
    cost = [0] * size
    for i, site in enumerate(route):
        nxt[site] = route[(i + 1) % len(route)]
        planned = drive + i * drift
        cost[site] = draw(planned // 2 + 1) - planned // 4
    for bay in range(len(route), size):
        nxt[bay] = route[draw(len(route))]
        cost[bay] = draw(121) - 40
    queries = tuple((draw(size), draw(201) if draw(2) else draw(stops + 2))
                    for _ in range(1 + draw(16)))
    return tuple(nxt), tuple(cost), queries


def generate(seed, count):
    """Return the requested prefix of independently shuffled dispatch sheets."""
    # A local integer recurrence fixes all sampling and permutation choices.
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    jobs = []
    while len(jobs) < count:
        stops = 1 + draw(18)
        trays = 1 + draw(5)
        drive = 300 + draw(301)
        drift = draw(35) - 12
        plan = {"n": stops, "trays": trays, "drive": drive, "drift": drift}
        issued = stops * trays + stops * (stops - 1) // 2
        sheet = [
            ("sum", MASS, _orders(draw, stops, trays)),
            ("ranges", TRAY_TIME, plan),
            ("step", "", _inventory(draw, issued)),
            ("walk", "", _rounds(draw, stops, drive, drift)),
        ]
        _shuffle(sheet, draw)
        jobs.extend(sheet)
    return tuple(jobs[:count])


def direct(kind, source, data):
    """Run each calculation literally on the supplied dispatch data."""
    if kind == "sum":
        orders, packs = data["orders"], data["packs"]
        return sum((line[1] * pack[1] + line[2]) * pack[2] + line[1] * pack[3] + line[3]
                   for line in orders for pack in packs if pack[0] == line[0])
    if kind == "ranges":
        n, trays = data["n"], data["trays"]
        drive, drift = data["drive"], data["drift"]
        return sum((trays + i) * (drive + j * drift) for i in range(n) for j in range(i + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            updated = []
            for row in matrix:
                value = row[-1]
                for col in range(len(state)):
                    value += row[col] * state[col]
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for site, hops in queries:
            total = 0
            for _ in range(hops):
                total += cost[site]
                site = nxt[site]
            answers.append((site, total))
        return tuple(answers)
    raise ValueError("unknown calculation")
