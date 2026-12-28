"""Incremental existential queries over a mutable indexed input."""

import random


def _accept(table, word):
    state = 0
    for symbol in word:
        state = table[16 * state + symbol]
    return state & 1


def _feasible(durations, plan):
    finish = 0
    for job, ready, due in plan:
        if finish < ready:
            finish = ready
        finish += durations[job]
        if finish > due:
            return False
    return True


def _covers(points, ring):
    x, y = points[ring[-1]]
    inside = False
    for i in ring:
        u, v = points[i]
        if y <= 0 < v:
            inside ^= x * v > u * y
        elif v <= 0 < y:
            inside ^= x * v < u * y
        x, y = u, v
    return inside


def _setup(payload):
    kind, cells, rows, edits = payload
    if kind == "automaton":
        test = _accept
    elif kind == "schedule":
        test = _feasible
    elif kind == "coverage":
        test = _covers
    else:
        raise ValueError(kind)
    return list(cells), rows, edits, test


def direct(payload):
    cells, rows, edits, test = _setup(payload)
    answers = []
    for key, value in edits:
        cells[key] = value
        for row in rows:
            if test(cells, row):
                answers.append(True)
                break
        else:
            answers.append(False)
    return tuple(answers)


def _search(cells, rows, test, old):
    for row in rows:
        if row is not old and test(cells, row):
            return row
    return None


def strong(payload):
    cells, rows, edits, test = _setup(payload)
    answers = []
    winner = None
    for key, value in edits:
        cells[key] = value
        if winner is None or not test(cells, winner):
            winner = _search(cells, rows, test, winner)
        answers.append(winner is not None)
    return tuple(answers)


class _Watch:
    def __init__(self, cells):
        self.cells = cells
        self.keys = set()

    def __getitem__(self, i):
        self.keys.add(i)
        return self.cells[i]


def optimized(payload):
    cells, rows, edits, test = _setup(payload)
    answers = []
    watch = _Watch(cells)
    keys = watch.keys
    winner = None
    used = False
    pause = 0
    for step, (key, value) in enumerate(edits):
        cells[key] = value
        if keys:
            if key not in keys:
                answers.append(winner is not None)
                used = True
                continue
            keys.clear()
            if not used:
                pause = 12
        if pause or not step:
            if pause:
                pause -= 1
            if winner is None or not test(cells, winner):
                winner = _search(cells, rows, test, winner)
        elif winner is None:
            # A second negative result can certify the entire failed search.
            used = False
            winner = _search(watch, rows, test, None)
            if winner is not None:
                keys.clear()
        elif not test(watch, winner):
            keys.clear()
            winner = _search(cells, rows, test, winner)
        else:
            used = False
        answers.append(winner is not None)
    return tuple(answers)


def _machine(draw, states, alphabet, width, count, steps):
    cells = [draw(states) for _ in range(states * 16)]
    initial = tuple(cells)
    words = tuple(bytes(draw(alphabet) for _ in range(width)) for _ in range(count))
    edits = []
    for _ in range(steps):
        key = draw(states) * 16 + draw(alphabet)
        cells[key] = (cells[key] + 1 + draw(states - 1)) % states
        edits.append((key, cells[key]))
    # Finish the edit session by clearing the start state's active transitions.
    edits.extend((symbol, 0) for symbol in range(alphabet))
    return "automaton", initial, words, tuple(edits)


def _schedule(draw):
    size, n = 26, 12
    cells = (9,) + tuple(6 + draw(7) for _ in range(size * n))
    plans = []
    for i in range(n):
        plan = [(0, 0, 9 + i % 4)]
        plan.extend((1 + i * size + j, 9 * j + 3, 9 * (j + 2) + 12)
                    for j in range(size))
        plans.append(tuple(plan))
    edits = []
    for t in range(256):
        if t % 24 == 0:
            edits.append((0, 7 + draw(9)))
        else:
            edits.append((1 + draw(len(cells) - 1), 6 + draw(7)))
    return "schedule", cells, tuple(plans), tuple(edits)


def _coverage(draw):
    cells, rings, edits = [], [], []
    near = 1 + draw(2)
    for i in range(16):
        # Square boundaries with movable vertices along each edge.
        x0 = -5 if i == near else 20 + draw(80)
        y0 = -40 if i == near else -20 - draw(40)
        first = len(cells)
        for dx, dy, sx, sy in ((0, 0, 10, 0), (80, 0, 0, 10),
                               (80, 80, -10, 0), (0, 80, 0, -10)):
            for j in range(8):
                cells.append((x0 + dx + sx * j, y0 + dy + sy * j))
        rings.append(tuple(range(first, len(cells))))
    # Include tentative moves of the near boundary followed by undo.
    current = list(cells)
    handle = rings[near][28]
    for t in range(256):
        if t % 96 == 48:
            edits.extend(((handle, (2 + draw(5), 0)), (handle, current[handle])))
            continue
        key = draw(len(cells))
        x, y = cells[key]
        current[key] = (x + draw(9) - 4, y + draw(9) - 4)
        edits.append((key, current[key]))
    return "coverage", tuple(cells), tuple(rings), tuple(edits)


def cases(seed):
    rng = random.Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {
        "first": _machine(draw, 64, 16, 52, 2, 240),
        "second": _schedule(draw),
        "third": _coverage(draw),
        "adverse": _machine(draw, 2, 2, 7, 3, 240),
    }


def label():
    return ("Does an edited automaton accept any sample word?",
            "Does any sequential work plan still meet its deadlines?",
            "Does any edited polygon cover the reference point?",
            "Frequently edited transitions in a tiny automaton")
