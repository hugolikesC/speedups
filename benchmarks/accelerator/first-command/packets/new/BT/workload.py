"""A grocery packer's paper bands, sample trays and packing-line forecasts."""

BANDS = (
    "sum((order[1]*order[2] + order[3]) * (2*(band[1] + band[2]) + band[3]) "
    "for order in orders for band in bands if band[0] == order[0])"
)
TRAYS = "sum((2*pitch*(i + j + 2) + seam)*copies for i in range(n) for j in range(i + 1))"


def _advance(stages, feed):
    # Transfer each buffer at once. A zero feed lets the belt drain.
    size = stages + 2
    rows = [[0] * (size + 1) for _ in range(size)]
    rows[0][0] = 1
    rows[0][-1] = -feed
    rows[1][-1] = feed
    for index in range(2, size):
        rows[index][index - 1] = 1
    rows[-1][size - 1] = 1
    return tuple(tuple(row) for row in rows)


def _review(draw):
    # Stock codes select a pack cross-section and a glued overlap.
    code = 100 + draw(8800)
    bands = tuple((code + i, 65 + draw(116), 25 + draw(71), 8 + draw(15))
                  for i in range(2 + draw(8)))
    orders = tuple((code + draw(len(bands)), 1 + draw(80),
                    (4, 6, 8, 10, 12, 16, 24)[draw(7)], draw(10))
                   for _ in range(1 + draw(18)))

    # Prototype rectangular trays using square cells in one pack format.
    _, width, depth, seam = bands[draw(len(bands))]
    trays = {"n": draw(19), "pitch": max(width, depth) + 2 + draw(7),
             "seam": seam, "copies": 1 + draw(4)}

    # Counts are unwrapped packs, successive buffers, then completed packs.
    stages = 1 + draw(3)
    rate = 8 + draw(40)
    state = (7000 + draw(2401),) + tuple(draw(rate + 1) for _ in range(stages)) + (draw(200),)
    schedule = tuple(_advance(stages, 0 if i and draw(6) == 0 else rate + draw(9) - 4)
                     for i in range(1 + draw(4)))
    line = (state, schedule, draw(121))

    # Each cutter trims up to two leader pieces and then repeats a pack mix.
    nxt, lengths = [], []
    for _ in range(1 + draw(4)):
        for _ in range(draw(3)):
            nxt.append(len(nxt) + 1)
            lengths.append(25 + draw(96))
        first = len(nxt)
        for _ in range(2 + draw(7)):
            _, width, depth, seam = bands[draw(len(bands))]
            nxt.append(len(nxt) + 1)
            lengths.append(2 * (width + depth) + seam)
        nxt[-1] = first
    queries = tuple((draw(len(nxt)), draw(201)) for _ in range(1 + draw(16)))
    cutters = (tuple(nxt), tuple(lengths), queries)

    jobs = [
        ("sum", BANDS, {"orders": orders, "bands": bands}),
        ("ranges", TRAYS, trays),
        ("step", "", line),
        ("walk", "", cutters),
    ]
    for i in range(3, 0, -1):
        j = draw(i + 1)
        jobs[i], jobs[j] = jobs[j], jobs[i]
    return jobs


def generate(seed, count):
    state = (seed * 2654435761 + 1013904223) & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    jobs = []
    while len(jobs) < count:
        jobs.extend(_review(draw)[:count - len(jobs)])
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        orders = data["orders"]
        bands = data["bands"]
        return sum((order[1]*order[2] + order[3]) * (2*(band[1] + band[2]) + band[3])
                   for order in orders for band in bands if band[0] == order[0])
    if kind == "ranges":
        n = data["n"]
        pitch = data["pitch"]
        seam = data["seam"]
        copies = data["copies"]
        return sum((2*pitch*(i + j + 2) + seam)*copies for i in range(n) for j in range(i + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            updated = []
            for row in schedule[tick % len(schedule)]:
                value = row[-1]
                for index, field in enumerate(state):
                    value += row[index] * field
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        result = []
        for state, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += cost[state]
                state = nxt[state]
            result.append((state, total))
        return tuple(result)
    raise ValueError("Unknown operation")
