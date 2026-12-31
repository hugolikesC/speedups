"""Run a records archive's opening checks for successive storage wings."""


PULL_SOURCE = (
    "sum(p[1]*(r[1] + p[2]*r[2] + p[3]*r[3]) "
    "for p in pulls for r in racks if r[0] == p[0])"
)
SPAN_SOURCE = (
    "sum(setup + i*stride + (j - i + 1)*scan "
    "for j in range(n) for i in range(j + 1))"
)


class _Choices:
    """A local integer sequence with explicit sampling and shuffle rules."""

    def __init__(self, seed):
        self.value = (seed * 1_000_003 + 37) % 2_147_483_646 + 1

    def below(self, limit):
        self.value = (48_271 * self.value) % 2_147_483_647
        return (self.value * limit) // 2_147_483_647

    def shuffle(self, values):
        for i in range(len(values) - 1, 0, -1):
            j = self.below(i + 1)
            values[i], values[j] = values[j], values[i]


def _pulls(choices, stride, scan):
    # A series occupies one or more racks. Every pull in its group needs
    # the given quantities from each rack that holds that series.
    rack_count = 1 + choices.below(18)
    series = 1 + choices.below(min(6, rack_count))
    racks = []
    for position in range(rack_count):
        code = position if position < series else choices.below(series)
        locate = scan + position * stride
        racks.append((code, locate, 2 + choices.below(6), 8 + choices.below(12)))
    choices.shuffle(racks)
    pulls = []
    for _ in range(1 + choices.below(18)):
        folders = choices.below(6)
        boxes = choices.below(4)
        if not (folders or boxes):
            folders = 1
        pulls.append((choices.below(series), 1 + choices.below(12), folders, boxes))
    return "sum", PULL_SOURCE, {"pulls": tuple(pulls), "racks": tuple(racks)}


def _circulation(choices):
    # State holds available boxes, boxes due in each successive hour,
    # and accumulated box-hours of use. A return can be issued immediately.
    delay = 1 + choices.below(3)
    d = delay + 2
    due = tuple(choices.below(19) for _ in range(delay))
    state = (120 + choices.below(720),) + due + (0,)
    transfers = []
    for age in range(1, delay):
        row = [0] * (d + 1)
        row[age + 1] = 1
        transfers.append(tuple(row))
    usage = (0,) + (1,) * (delay + 1) + (0,)
    schedule = []
    for _ in range(1 + choices.below(4)):
        issued = choices.below(19)
        available = (1, 1) + (0,) * delay + (-issued,)
        new_loans = (0,) * d + (issued,)
        schedule.append((available, *transfers, new_loans, usage))
    return "step", "", (state, tuple(schedule), choices.below(121))


def _locations(choices, stride, scan):
    # Work backwards from the newest shelf labels. A displaced label
    # points to a newer location. Current labels cost nothing to follow.
    n = 2 + choices.below(39)
    order = list(range(n))
    choices.shuffle(order)
    nxt = list(range(n))
    cost = [0] * n
    for i in range(1, n):
        if i > 1 and choices.below(9) == 0:
            continue
        here = order[i]
        newer = i - 1 if choices.below(4) else choices.below(i)
        there = order[newer]
        nxt[here] = there
        cost[here] = scan + abs(here - there) * stride
    queries = []
    for _ in range(1 + choices.below(16)):
        label = choices.below(n)
        budget = choices.below(201) if choices.below(3) == 0 else choices.below(1 + n)
        queries.append((label, budget))
    return "walk", "", (tuple(nxt), tuple(cost), tuple(queries))


def generate(seed, count):
    """Return an ordered prefix of independently shuffled four-job wing reports."""
    choices = _Choices(seed)
    jobs = []
    while len(jobs) < count:
        stride = 1 + choices.below(8)
        scan = 3 + choices.below(16)
        order = ["sum", "ranges", "step", "walk"]
        choices.shuffle(order)
        for kind in order:
            if kind == "sum":
                job = _pulls(choices, stride, scan)
            elif kind == "ranges":
                data = {"n": choices.below(19), "setup": 12 + choices.below(64),
                        "stride": stride, "scan": scan}
                job = kind, SPAN_SOURCE, data
            elif kind == "step":
                job = _circulation(choices)
            else:
                job = _locations(choices, stride, scan)
            jobs.append(job)
            if len(jobs) == count:
                break
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        pulls = data["pulls"]
        racks = data["racks"]
        return sum(p[1]*(r[1] + p[2]*r[2] + p[3]*r[3])
                   for p in pulls for r in racks if r[0] == p[0])
    if kind == "ranges":
        n = data["n"]
        setup = data["setup"]
        stride = data["stride"]
        scan = data["scan"]
        return sum(setup + i*stride + (j - i + 1)*scan
                   for j in range(n) for i in range(j + 1))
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
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, ticks in queries:
            total = 0
            position = start
            for _ in range(ticks):
                total += cost[position]
                position = nxt[position]
            answers.append((position, total))
        return tuple(answers)
    raise ValueError("Unrecognized archive calculation")
