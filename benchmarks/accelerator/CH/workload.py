"""Completion previews for independent short print runs."""

from operator import itemgetter
from random import Random


# Each press has a queue delay, loaded stock, and two sheet rates.
_BAYS = (
    (("ready0", "tray0", "simplex0", "duplex0"), ("ready1", "tray1", "simplex1", "duplex1")),
    (("ready2", "tray2", "simplex2", "duplex2"), ("ready3", "tray3", "simplex3", "duplex3")),
    (("ready4", "tray4", "simplex4", "duplex4"), ("ready5", "tray5", "simplex5", "duplex5")),
    (("ready6", "tray6", "simplex6", "duplex6"), ("ready7", "tray7", "simplex7", "duplex7")),
)
_LOAD = ("load_plain", "load_gloss", "load_recycled", "load_cover")
_REAM = 500


def label():
    return "Printer farm batch completion previews"


def score(item, read):
    """Seconds until the earliest finish, or zero for no eligible press."""
    band, offset = divmod(item, _REAM)
    bay, recipe = divmod(band, 8)
    paper, two_sided = divmod(recipe, 2)
    work = (offset + 1) * 60
    best = 0
    for machine in _BAYS[bay]:
        delay = read(machine[0])
        if delay < 0:
            continue
        rate = read(machine[2 + two_sided])
        if rate == 0:
            continue
        if read(machine[1]) != paper:
            setup = read(_LOAD[paper])
            if setup < 0:
                continue
            delay += setup
        seconds = delay + (work + rate - 1) // rate
        if not best or seconds < best:
            best = seconds
    return best


def post(value):
    """Report the first five-minute deadline the job can meet."""
    return (value + 299) // 300


def _line(state, fields, paper, setup):
    """Capacity at deadline j is stride * j minus debt, in whole sheets."""
    ready, tray, speed = fields
    delay = state[ready]
    rate = state[speed]
    if delay < 0 or not rate:
        return 0, 0
    if state[tray] != paper:
        if setup < 0:
            return 0, 0
        delay += setup
    return 5 * rate, (delay * rate + 59) // 60


def _frontier(fast, slow):
    """Remove any press which cannot improve a deadline up to one ream."""
    if fast[0] < slow[0]:
        fast, slow = slow, fast
    if not slow[0]:
        return fast, (0, 0)
    # The capacity difference is nondecreasing in the deadline. Check
    # the first useful slot of the slower press and its last partial slot.
    slope = fast[0] - slow[0]
    gap = fast[1] - slow[1]
    if slope * (slow[1] // slow[0] + 1) >= gap:
        return fast, (0, 0)
    if slope * ((slow[1] + _REAM - 1) // slow[0]) <= gap:
        return slow, (0, 0)
    return fast, slow


def _strip(fast, slow):
    """Invert the larger of two capacities into runs of deadline numbers."""
    step, debt = fast
    other, cost = slow
    if not step:
        return bytes(_REAM)
    slot = 1 + debt // step
    if other:
        slot = min(slot, 1 + cost // other)
    a = step * slot - debt
    b = other * slot - cost
    values = bytearray()
    covered = 0
    while covered < _REAM:
        end = a if a > b else b
        if end > _REAM:
            end = _REAM
        values.extend(bytes((slot,)) * (end - covered))
        covered = end
        a += step
        b += other
        slot += 1
    return bytes(values)


def special(payload):
    """Update the affected quantity tables and gather each complete frame."""
    initial, frames = payload
    state = dict(initial)
    dependencies = {}
    bands = []
    for left, right in _BAYS:
        for paper, setup in enumerate(_LOAD):
            for mode in (2, 3):
                a = left[0], left[1], left[mode]
                b = right[0], right[1], right[mode]
                bit = 1 << len(bands)
                for name in (*a, *b, setup):
                    dependencies[name] = dependencies.get(name, 0) | bit
                bands.append((a, b, paper, setup))

    values = bytearray(len(bands) * _REAM)
    installed = [None] * len(bands)
    dirty = (1 << len(bands)) - 1
    memo = {}
    answers = []
    for changes, items in frames:
        for name, value in changes:
            if value != state[name]:
                state[name] = value
                dirty |= dependencies[name]
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            index = bit.bit_length() - 1
            left, right, paper, field = bands[index]
            setup = state[field]
            key = _frontier(_line(state, left, paper, setup),
                            _line(state, right, paper, setup))
            strip = memo.get(key)
            if strip is None:
                strip = memo[key] = _strip(*key)
            if strip == installed[index]:
                continue
            installed[index] = strip
            start = index * _REAM
            values[start:start + _REAM] = strip
        # The input contract supplies at least eight positions per frame.
        answers.append(itemgetter(*items)(values))
    return tuple(answers)


def _shuffle(values, draw):
    for i in range(len(values) - 1, 0, -1):
        j = draw(i + 1)
        values[i], values[j] = values[j], values[i]


def _initial(draw):
    fields = []
    for pair in _BAYS:
        for ready, tray, simplex, duplex in pair:
            rate = (40, 48, 60, 72, 90)[draw(5)]
            fields.extend(((ready, 15 * draw(65)), (tray, draw(4)),
                           (simplex, rate), (duplex, rate // 2 if draw(5) else 0)))
    for i, name in enumerate(_LOAD):
        fields.append((name, 60 + 30 * i + 15 * draw(6)))
    return tuple(fields)


def _ticket(recipe, draw):
    # Standard order sizes and exact quantities from the order entry form.
    standard = (10, 20, 25, 40, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500)
    sheets = standard[draw(len(standard))] if draw(4) else 1 + draw(_REAM)
    return recipe * _REAM + sheets - 1


def _previews(tickets):
    # The board shows four possible bays for each ticket, in column order.
    return tuple(ticket + bay * 8 * _REAM for ticket in tickets for bay in range(4))


def _ordinary(draw):
    initial = _initial(draw)
    # Worklists for inserts, leaflets, photos, recycled programmes and cards.
    recipes = (0, 1, 2, 5, 6)
    boards = [[_ticket(recipe, draw) for _ in range(14 + draw(9))] for recipe in recipes]
    order = list(range(len(boards)))
    prior = None
    frames = []
    for cycle in range(6):
        _shuffle(order, draw)
        if prior is None:
            prior = order[-1]
        elif order[0] == prior:
            order[0], order[1] = order[1], order[0]
        for current in order:
            changes = []
            if frames and draw(4):
                press = draw(8)
                changes.append((f"ready{press}", 15 * draw(81)))
                if draw(3) == 0:
                    changes.append((f"tray{press}", recipes[current] // 2))
            if cycle and current == order[-1]:
                changes.append((_LOAD[draw(4)], 60 + draw(13) * 15))
            active = boards[current]
            for _ in range(1 + draw(3)):
                active[draw(len(active))] = _ticket(recipes[current], draw)
            previous = boards[prior]
            tickets = []
            for j in range(max(len(active), len(previous))):
                if j < len(active):
                    tickets.append(active[j])
                if j < len(previous):
                    tickets.append(previous[j])
            frames.append((tuple(changes), _previews(tickets)))
            prior = current
    return initial, tuple(frames)


def _adverse(draw):
    initial = _initial(draw)
    frames = []
    for _ in range(30):
        # A shift-wide update replaces queue estimates and reports tray
        # changes, unavailable modules and occasional stock shortages.
        changes = []
        for press in range(8):
            wait = 5 * draw(481) if draw(10) else -1
            changes.append((f"ready{press}", wait))
            if draw(2):
                changes.append((f"tray{press}", draw(4)))
            if draw(4) == 0:
                changes.append((f"duplex{press}", (0, 18, 24, 30, 36, 45)[draw(6)]))
        changes.append((_LOAD[draw(4)], 30 + draw(391) if draw(6) else -1))
        tickets = [draw(8) * _REAM + draw(_REAM) for _ in range(32 + draw(25))]
        frames.append((tuple(changes), _previews(tickets)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}
