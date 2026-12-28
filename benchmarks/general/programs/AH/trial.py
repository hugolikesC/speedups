"""Maintain all rows of a live display after each individual cell replacement."""

from random import Random


def label():
    return ("Parcel arrival times under route and handling changes",
            "Caption line breaks after word width corrections",
            "Earliest consecutive booking slots after capacity changes",
            "Shared brand name changes across many captions")


def _arrival(cells, request):
    leg, clock = request
    while leg != -1:
        leg, opening, duration = cells[leg]
        if clock < opening:
            clock = opening
        clock += duration
    return clock


def _caption(cells, request):
    limit, words = request
    breaks = []
    used = 0
    for j, word in enumerate(words):
        width = cells[word]
        if used and used + 1 + width > limit:
            breaks.append(j)
            used = width
        else:
            used += width + (used != 0)
    return tuple(breaks), used


def _booking(cells, request):
    start, stop, people, length = request
    run = 0
    for i in range(start, stop):
        if cells[i] >= people:
            run += 1
            if run == length:
                return i + 1 - length
        else:
            run = 0
    return None


def _program(kind):
    if kind == "parcel":
        return _arrival
    if kind == "caption":
        return _caption
    if kind == "booking":
        return _booking
    raise ValueError("Unknown display")


def direct(payload):
    kind, initial, rows, edits = payload
    evaluate = _program(kind)
    cells = list(initial)
    frame = tuple(evaluate(cells, r) for r in rows)
    frames = [frame]
    for i, value in edits:
        if cells[i] != value:
            cells[i] = value
            frame = tuple(evaluate(cells, r) for r in rows)
        frames.append(frame)
    return tuple(frames), tuple(cells)


class _Path:
    """One row's current dynamic read set for the validation control."""

    def __init__(self, cells):
        self.cells = cells

    def __getitem__(self, index):
        self.seen.add(index)
        return self.cells[index]


def strong(payload):
    kind, initial, rows, edits = payload
    return _validate(kind, initial, rows, edits, _program(kind))


def _validate(kind, initial, rows, edits, evaluate):
    cells = list(initial)
    path = None
    if kind == "parcel":
        path = _Path(cells)
        interests = [set() for _ in rows]
        answers = []
        for row, seen in zip(rows, interests):
            path.seen = seen
            answers.append(evaluate(path, row))
    else:
        if kind == "caption":
            interests = [set(words) for _, words in rows]
        else:
            interests = [range(a, b) for a, b, _, _ in rows]
        answers = [evaluate(cells, row) for row in rows]
    frame = tuple(answers)
    frames = [frame]
    for i, value in edits:
        if cells[i] != value:
            cells[i] = value
            changed = False
            for j, interest in enumerate(interests):
                if i in interest:
                    if path is not None:
                        interest.clear()
                        path.seen = interest
                        answers[j] = evaluate(path, rows[j])
                    else:
                        answers[j] = evaluate(cells, rows[j])
                    changed = True
            if changed:
                frame = tuple(answers)
        frames.append(frame)
    return tuple(frames), tuple(cells)


class _Readers:
    """One bit per output row, recorded at the cells it actually reads."""

    def __init__(self, cells):
        self.cells = cells
        self.masks = [0] * len(cells)

    def __getitem__(self, index):
        self.masks[index] |= self.bit
        return self.cells[index]


def _index(cells, rows, evaluate):
    view = _Readers(cells)
    answers = []
    for j, row in enumerate(rows):
        view.bit = 1 << j
        answers.append(evaluate(view, row))
    return view, answers


def optimized(payload):
    kind, initial, rows, edits = payload
    return _maintain(initial, rows, edits, _program(kind))


def _maintain(initial, rows, edits, evaluate):
    cells = list(initial)
    view, answers = _index(cells, rows, evaluate)
    frame = tuple(answers)
    frames = [frame]
    hot = None
    half = len(rows) // 2
    for i, value in edits:
        if cells[i] != value:
            cells[i] = value
            if hot is None:
                bits = view.masks[i]
                if bits.bit_count() > half:
                    hot = i
                    view = answers = None
            if hot == i:
                # Bypass recording while one heavily shared cell keeps changing.
                frame = tuple(evaluate(cells, row) for row in rows)
            elif hot is not None:
                # First different edit after bypass. Rebuild on the new state.
                view, answers = _index(cells, rows, evaluate)
                frame = tuple(answers)
                hot = None
            elif bits:
                # Clear only this cell. Old marks elsewhere are conservative.
                view.masks[i] = 0
                while bits:
                    j = bits.bit_length() - 1
                    view.bit = 1 << j
                    answers[j] = evaluate(view, rows[j])
                    bits ^= view.bit
                frame = tuple(answers)
        frames.append(frame)
    return tuple(frames), tuple(cells)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    count, changes = 96, 80

    # Four stages, with local alternatives and shared final depots.
    def leg(i):
        stage = i // count
        if stage == 3:
            dest = -1
        elif stage == 2:
            dest = 3 * count + pick(count // 3)
        else:
            dest = (stage + 1) * count + (i + pick(4)) % count
        return dest, 10 * stage + pick(15), 3 + pick(25)

    network = tuple(leg(i) for i in range(3 * count + count // 3))
    parcels = tuple((j, pick(30)) for j in range(count))
    updates = []
    for _ in range(changes):
        i = pick(len(network))
        updates.append((i, leg(i)))
    first = "parcel", network, parcels, tuple(updates)

    def captions(shared):
        widths = tuple(2 + pick(10) for _ in range(4 * count))
        rows = []
        for j in range(count):
            words = tuple(1 + pick(len(widths) - 1) for _ in range(4 + pick(3)))
            if shared and j % 3:
                words = (0,) + words[1:]
            rows.append((12 + pick(15), words))
        edits = []
        for _ in range(changes):
            words = rows[pick(count)][1]
            i = 0 if shared else words[pick(len(words))]
            edits.append((i, 2 + pick(10)))
        return "caption", widths, tuple(rows), tuple(edits)

    second = captions(False)
    capacity = tuple(pick(15) for _ in range(3 * count))
    requests = []
    for _ in range(count):
        a = pick(len(capacity) - 8)
        requests.append((a, a + 5 + pick(5), 2 + pick(8), 2 + pick(2)))
    changes_of_capacity = tuple((pick(len(capacity)), pick(15)) for _ in range(changes))
    third = "booking", capacity, tuple(requests), changes_of_capacity
    return {"first": first, "second": second, "third": third, "adverse": captions(True)}
