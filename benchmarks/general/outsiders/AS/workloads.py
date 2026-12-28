"""Quarter-hour room calendars with ordered reservation updates."""

from random import Random


def label():
    return ("Meeting room usage and last booking end by building",
            "Small floor display during campus-wide calendar refreshes")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def reservation():
        start = 32 + draw(41)
        length = (1, 2, 3, 4, 6, 8)[draw(6)]
        return ((1 << length) - 1) << start

    def book(slots):
        taken = sum(slots)
        for _ in range(5):
            event = reservation()
            if not taken & event:
                slots.append(event)
                break

    def change(slots):
        if slots and draw(5) < 2:
            slots.pop(draw(len(slots)))
        else:
            book(slots)

    buildings, floors = [], []
    n = 0
    for _ in range(8):
        start = n
        for _ in range(3 + draw(3)):
            end = n + 6 + draw(6)
            floors.append((n, end))
            n = end
        buildings.append((start, n))

    calendars = []
    for _ in range(n):
        slots = []
        for _ in range(draw(8)):
            book(slots)
        calendars.append(tuple(slots))
    initial = tuple(map(sum, calendars))

    # A planner changes buildings and occasionally opens the campus overview.
    live = list(map(list, calendars))
    board = []
    view = buildings[draw(len(buildings))]
    mode = 0
    for _ in range(44 + draw(9)):
        if draw(4) == 0:
            view = buildings[draw(len(buildings))]
        if draw(3) == 0:
            mode ^= 1
        lo, hi = (0, n) if draw(8) == 0 else view
        edits = []
        for _ in range(draw(4)):
            i = draw(n)
            change(live[i])
            edits.append((i, (sum(live[i]),)))
        board.append((mode, tuple(edits), lo, hi))

    # Calendar gateways send a complete floor snapshot after a local batch.
    live = list(map(list, calendars))
    panel = []
    lo, hi = floors[draw(len(floors))]
    for _ in range(40 + draw(9)):
        edits = []
        for _ in range(2 + draw(4)):
            a, b = floors[draw(len(floors))]
            for _ in range(1 + draw(4)):
                change(live[a + draw(b - a)])
            edits.append((a, tuple(map(sum, live[a:b]))))
        panel.append((0, tuple(edits), lo, hi))

    return {"ordinary": ("bitmap", initial, tuple(board)),
            "adverse": ("bitmap", initial, tuple(panel))}


def _words(row):
    return len(row.split())


def _letters(row):
    return len(row) - row.count(b" ")


def special(payload):
    """Keep the two immutable replies for the current display window."""
    tag, initial, requests = payload
    if tag == "bitmap":
        views = (int.bit_count, int.bit_length)
    elif tag == "levels":
        views = (min, max)
    elif tag == "copy":
        views = (_words, _letters)
    else:
        raise ValueError(tag)

    rows = list(initial)
    previous_lo = previous_hi = 0
    cached = [None, None]
    answers = []
    for mode, edits, lo, hi in requests:
        refresh = lo != previous_lo or hi != previous_hi
        for start, patch in edits:
            if patch:
                end = start + len(patch)
                rows[start:end] = patch
                if start < hi and end > lo:
                    refresh = True
        if refresh:
            cached[0] = cached[1] = None
            previous_lo, previous_hi = lo, hi
        answer = cached[mode]
        if answer is None:
            answer = bytes(map(views[mode], rows[lo:hi]))
            cached[mode] = answer
        answers.append(answer)
    return tuple(answers)
