"""Crew planning for a sequence of theatre prop changes."""


SUM = ("sum(prop[1] * cue[1] * (prop[2] + prop[3] + cue[2] + cue[3]) "
       "for prop in props for cue in cues if cue[0] == prop[0])")
RANGES = ("sum(reset + (last - first + 1) * change "
          "for last in range(n) for first in range(last + 1))")


class _Draw:
    """A local integer sequence with a fixed update and shuffle order."""

    def __init__(self, seed):
        self.value = 1 + seed % 2_147_483_646

    def __call__(self, low, high):
        self.value = self.value * 48_271 % 2_147_483_647
        return low + self.value % (high - low + 1)

    def shuffle(self, items):
        for i in range(len(items) - 1, 0, -1):
            j = self(0, i)
            items[i], items[j] = items[j], items[i]


def _plan(draw):
    carts = draw(2, 5)
    changes = draw(1, 18)
    # The two lists share a cart number. Each call handles every copy
    # on that cart once per run, including both journeys across the wings.
    props = tuple((i % carts, draw(1, 4), draw(1, 7), draw(1, 9))
                  for i in range(draw(1, 18)))
    cues = tuple((draw(0, min(carts, len(props)) - 1), draw(1, 6),
                  draw(2, 12), draw(2, 12)) for _ in range(changes))
    tables = {"props": props, "cues": cues}

    # The director may rehearse only part of the change list.
    span = changes if draw(0, 2) else draw(0, changes)
    drills = {"n": span, "change": 2 * draw(9, 36), "reset": draw(10, 90)}

    # Carts move between stations. Each row selects one incoming cart
    # and adjusts its stock relative to a common target.
    state = tuple(draw(-4, 12) for _ in range(carts))
    schedule = []
    for _ in range(draw(1, 4)):
        incoming = list(range(carts))
        draw.shuffle(incoming)
        matrix = []
        for origin in incoming:
            row = [0] * carts
            row[origin] = 1
            row.append(draw(-4, 4))
            matrix.append(tuple(row))
        schedule.append(tuple(matrix))
    stock = state, tuple(schedule), draw(0, 120)

    # Each change has a strike and a placement, with optional extra cues.
    # A combined action can skip the next cue. A retake repeats a suffix.
    actions = 2 * changes + draw(0, 4)
    nxt = list(range(1, actions + 1))
    for i in range(actions - 2):
        if draw(0, 7) == 0:
            nxt[i] += 1
    nxt[-1] = draw(0, actions - 2)
    cost = tuple(draw(-8, 12) for _ in nxt)
    queries = tuple((draw(0, actions - 1), draw(0, 200))
                    for _ in range(draw(1, 16)))
    timing = tuple(nxt), cost, queries

    jobs = [("sum", SUM, tables), ("ranges", RANGES, drills),
            ("step", "", stock), ("walk", "", timing)]
    draw.shuffle(jobs)
    return jobs


def generate(seed, count):
    draw = _Draw(seed)
    jobs = []
    while len(jobs) < count:
        jobs.extend(_plan(draw))
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        props, cues = data["props"], data["cues"]
        return sum(prop[1] * cue[1] * (prop[2] + prop[3] + cue[2] + cue[3])
                   for prop in props for cue in cues if cue[0] == prop[0])
    if kind == "ranges":
        n, change, reset = data["n"], data["change"], data["reset"]
        return sum(reset + (last - first + 1) * change
                   for last in range(n) for first in range(last + 1))
    if kind == "step":
        state, schedule, ticks = data
        for t in range(ticks):
            updated = []
            for row in schedule[t % len(schedule)]:
                value = row[-1]
                for col, old in enumerate(state):
                    value += row[col] * old
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        replies = []
        for pos, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += cost[pos]
                pos = nxt[pos]
            replies.append((pos, total))
        return tuple(replies)
    raise ValueError(kind)
