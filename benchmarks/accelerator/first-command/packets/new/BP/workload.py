"""Rental and bench checks for a wildlife photography equipment desk."""

SUM_SOURCE = (
    "sum((rig[1] + head[1] + rig[2] + head[2]) * rig[3] * head[3] "
    "for rig in rigs for head in heads if head[0] >= rig[0])"
)
RANGES_SOURCE = (
    "sum((lead + (last - first + 1) * burst) * frame_mb "
    "for last in range(n) for first in range(last + 1))"
)


def _quotes(draw, frame_mb):
    # Mass or rated payload in grams, day rate and preparation fee in
    # cents, then the number of physical units available in this class.
    rigs = tuple((1200 + 100 * draw(74), 1800 + 50 * frame_mb + draw(1601),
                  100 + 25 * draw(25), 1 + draw(4)) for _ in range(1 + draw(18)))
    heads = tuple((1500 + 250 * draw(33), 600 + 25 * draw(97),
                   50 + 25 * draw(13), 1 + draw(6)) for _ in range(1 + draw(18)))
    return "sum", SUM_SOURCE, {"rigs": rigs, "heads": heads}


def _cards(draw, frame_mb, burst):
    # The active card is in slot zero. Write a burst plus preview frames
    # to that card before an optional rotation of the test carousel.
    d = 2 + draw(4)
    state = tuple(draw(8193) for _ in range(d))
    schedule = []
    stages = 1 + draw(4)
    for stage in range(stages):
        rotate = 1 if stage == stages - 1 else draw(2)
        written = (burst + draw(4)) * frame_mb
        rows = []
        for slot in range(d):
            old = (slot + rotate) % d
            coefficients = tuple(int(j == old) for j in range(d))
            rows.append(coefficients + (written if old == 0 else 0,))
        schedule.append(tuple(rows))
    return "step", "", (state, tuple(schedule), draw(121))


def _tour(draw, burst, shuffle):
    # A calibration lead-in joins a repeated pan sequence. The stop
    # numbers come from the controller and need not follow visit order.
    n = 2 + draw(39)
    order = list(range(n))
    shuffle(order)
    entry = draw(n - 1)
    angles = [draw(91) - 45 for _ in range(n)]
    nxt = [0] * n
    cost = [0] * n
    for i, here in enumerate(order):
        there = order[i + 1] if i + 1 < n else order[entry]
        nxt[here] = there
        travel = 8 * abs(angles[there] - angles[here])
        settle = 180 + draw(621)
        cost[here] = settle + 50 * burst + travel - 1200
    queries = tuple((draw(n), draw(201)) for _ in range(1 + draw(16)))
    return "walk", "", (tuple(nxt), tuple(cost), queries)


def generate(seed, count):
    """Group four checks per camera profile in varying dispatch order."""
    if not 0 <= count <= 128:
        raise ValueError("count must be between 0 and 128")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * limit) >> 64

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]

    jobs = []
    while len(jobs) < count:
        frame_mb = 16 + draw(75)
        burst = 2 + draw(15)
        test = {"n": draw(19), "lead": 1 + draw(8), "burst": burst, "frame_mb": frame_mb}
        group = [
            _quotes(draw, frame_mb),
            ("ranges", RANGES_SOURCE, test),
            _cards(draw, frame_mb, burst),
            _tour(draw, burst, shuffle),
        ]
        shuffle(group)
        jobs.extend(group[:count - len(jobs)])
    return tuple(jobs)


def direct(kind, source, data):
    """Run the literal calculation for a generated job."""
    if kind == "sum":
        rigs, heads = data["rigs"], data["heads"]
        return sum((rig[1] + head[1] + rig[2] + head[2]) * rig[3] * head[3]
                   for rig in rigs for head in heads if head[0] >= rig[0])
    if kind == "ranges":
        n, lead = data["n"], data["lead"]
        burst, frame_mb = data["burst"], data["frame_mb"]
        return sum((lead + (last - first + 1) * burst) * frame_mb
                   for last in range(n) for first in range(last + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            state = tuple(row[-1] + sum(a * b for a, b in zip(row, state)) for row in matrix)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        results = []
        for start, ticks in queries:
            total = 0
            here = start
            for _ in range(ticks):
                total += cost[here]
                here = nxt[here]
            results.append((here, total))
        return tuple(results)
    raise ValueError("unknown job kind")
