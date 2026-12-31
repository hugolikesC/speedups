"""A pottery studio's order, packing and production calculations."""


CLAY = (
    "sum((line[1] + line[2]) * (form[1] + form[2] + line[3] * form[3]) "
    "for line in orders for form in catalogue if form[0] == line[0])"
)
PAPER = (
    "sum(copies * (edge + 12 * gap) * (edge + 12 * gap) "
    "for depth in range(n) for gap in range(depth))"
)


class _Draw:
    """Local integer sequence with a fixed recurrence on every platform."""

    def __init__(self, seed):
        self.value = seed & ((1 << 64) - 1)

    def __call__(self, bound):
        self.value = (6364136223846793005 * self.value + 1442695040888963407) & (
            (1 << 64) - 1
        )
        return (self.value * bound) >> 64


def _kiln(draw):
    # Waiting for bisque, waiting for glaze, ready to ship, invoice cents.
    state = (draw(36), draw(40), draw(28), 0)
    price = 1400 + draw(4001)
    phases = (0, 1, 2) if draw(2) else (0, 0, 1, 2)
    start = draw(len(phases))
    schedule = []
    for phase in phases[start:] + phases[:start]:
        fire = int(phase == 0)
        glaze = int(phase == 1)
        ship = int(phase == 2)
        arrivals = 1 + draw(20)
        schedule.append((
            (1 - fire, 0, 0, 0, arrivals),
            (fire, 1 - glaze, 0, 0, 0),
            (0, glaze, 1 - ship, 0, 0),
            (0, 0, price * ship, 1, 0),
        ))
    return state, tuple(schedule), draw(121)


def _picking(draw, orders):
    # A main shelf circuit with short feeder aisles. The packing bench
    # at position zero needs extra time to exchange trays.
    loop = 6 + draw(25)
    nxt = list(range(1, loop)) + [0]
    for spur in range(draw(9)):
        nxt.append(len(nxt) - 1 if spur and draw(3) else draw(loop))
    seconds = [3 + draw(8) for _ in nxt]
    seconds[0] += 7 + draw(10)
    queries = tuple((draw(len(nxt)), line[1]) for line in orders)
    return tuple(nxt), tuple(seconds), queries


def generate(seed, count):
    draw = _Draw(seed)
    jobs = []
    while len(jobs) < count:
        # Each form lists body, trimming allowance and handle mass in grams.
        catalogue = tuple(
            (100 + i, 160 + draw(940), 12 + draw(80), 20 + draw(110))
            for i in range(1 + draw(18))
        )
        # Each order gives the form, pieces, spares and handles per piece.
        orders = tuple(
            (100 + draw(len(catalogue)), 1 + draw(120), draw(5), draw(3))
            for _ in range(1 + draw(16))
        )
        wrapping = {"n": 1 + draw(10), "copies": 1 + draw(36), "edge": 70 + draw(101)}
        batch = [
            ("sum", CLAY, {"orders": orders, "catalogue": catalogue}),
            ("ranges", PAPER, wrapping),
            ("step", "", _kiln(draw)),
            ("walk", "", _picking(draw, orders)),
        ]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            batch[i], batch[j] = batch[j], batch[i]
        jobs.extend(batch)
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        orders = data["orders"]
        catalogue = data["catalogue"]
        return sum(
            (line[1] + line[2]) * (form[1] + form[2] + line[3] * form[3])
            for line in orders for form in catalogue if form[0] == line[0]
        )
    if kind == "ranges":
        n, copies, edge = data["n"], data["copies"], data["edge"]
        return sum(
            copies * (edge + 12 * gap) * (edge + 12 * gap)
            for depth in range(n) for gap in range(depth)
        )
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            updated = []
            for row in schedule[tick % len(schedule)]:
                value = row[-1]
                for column, old in enumerate(state):
                    value += row[column] * old
                updated.append(value)
            state = tuple(updated)
        return state
    nxt, cost, queries = data
    answers = []
    for position, steps in queries:
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[position]
            position = nxt[position]
        answers.append((position, elapsed))
    return tuple(answers)
