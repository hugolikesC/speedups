"""Select four material requests from complete workshop noticeboard revisions."""

import re
from operator import itemgetter
from random import Random
from types import MappingProxyType


_SLOTS = 4
_LOAD = MappingProxyType({"paper": 40, "card": 20, "cloth": 5, "yarn": 10})
# Aisle at bay zero, setup minutes, usual materials.
_TOOLS = MappingProxyType({
    "printer": ("A", 3, ("paper", "card")),
    "cutter": ("B", 2, ("paper", "card", "cloth")),
    "press": ("C", 4, ("paper", "card", "cloth")),
    "loom": ("D", 5, ("yarn",)),
})
_PATTERN = (
    r"^PICK T[0-9]{4} (?P<units>[1-9][0-9]?) (?P<stock>paper|card|cloth|yarn) "
    r"(?P<location>[A-D](?:0[1-9]|1[0-6])) -> (?P<tool>printer|cutter|press|loom) "
    r"(?P<hour>09|1[0-7]):(?P<minute>[0-5][0-9])$"
)


def label():
    return "Stage workshop materials for upcoming tool bookings"


def _ticket(rng, number, tool, time):
    stock = rng.choice(_TOOLS[tool][2])
    units = rng.randint(1, min(99, 3 * _LOAD[stock]))
    location = f"{rng.choice('ABCD')}{rng.randint(1, 16):02d}"
    return f"PICK T{number:04d} {units} {stock} {location} -> {tool} {time}"


def _boards(rng):
    # A day has 36 quarter-hour slots per tool. A class can request
    # multiple materials for the same booking.
    tools = tuple(_TOOLS)
    slots = iter(rng.sample(range(36 * len(tools)), 40))
    boards = []
    for studio in range(1, 9):
        lines = [f"Supply board for studio {studio}"]
        for _ in range(5):
            tool, tick = divmod(next(slots), 36)
            time = f"{9 + tick // 4:02d}:{15 * (tick % 4):02d}"
            for _ in range(rng.choice((1, 2, 2))):
                line = _ticket(rng, studio * 100 + len(lines), tools[tool], time)
                lines.append("HOLD " + line if rng.randrange(8) == 0 else line)
        boards.append(lines)
    return boards


def _revise(rng, boards, revision):
    lines = rng.choice(boards)
    j = rng.randrange(1, len(lines))
    if lines[j].startswith("HOLD "):
        lines[j] = lines[j][5:]
    elif revision % 4 == 0:
        lines[j] = "HOLD " + lines[j]
    else:
        fields = lines[j].split()
        if revision % 4 == 1:
            fields[2] = str(1 + int(fields[2]) % 99)
        elif revision % 4 == 2:
            fields[4] = f"{rng.choice('ABCD')}{rng.randint(1, 16):02d}"
        else:
            lines.insert(j + 1, _ticket(rng, 9000 + revision, fields[-2], fields[-1]))
            return
        lines[j] = " ".join(fields)


def _snapshot(boards):
    return tuple("\n".join(lines) for lines in boards)


def inputs(seed):
    rng = Random(seed)
    boards = _boards(rng)
    local = [_snapshot(boards)]
    for revision in range(1, 24):
        _revise(rng, boards, revision)
        local.append(_snapshot(boards))
    turnover = tuple(_snapshot(_boards(rng)) for _ in range(24))
    return {"local": tuple(local), "turnover": turnover}


def _latest_start(captures):
    """Latest dispatch start, in minutes relative to 09:00."""
    units, stock, location, tool, hour, minute = captures
    aisle, setup, _ = _TOOLS[tool]
    loads = (int(units) - 1) // _LOAD[stock] + 1
    distance = int(location[1:]) + abs(ord(location[0]) - ord(aisle))
    trip = (distance + 5) // 6
    booked = (int(hour) - 9) * 60 + int(minute)
    return booked - setup - loads - (2 * loads - 1) * trip


def _priority(start):
    # Earlier five-minute dispatch windows rank first.
    return -(start // 5)


def direct(payload):
    find = re.compile(_PATTERN, re.MULTILINE).finditer
    by_priority = itemgetter(0)
    replies = []
    for documents in payload:
        rows = [(_priority(_latest_start(m.groups())), board, m)
                for board, text in enumerate(documents) for m in find(text)]
        rows.sort(key=by_priority, reverse=True)
        replies.append(tuple((board, *m.span(), m[0]) for _, board, m in rows[:_SLOTS]))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_PATTERN, re.MULTILINE)
    dispatch = engine.map(_latest_start).then(_priority)
    rankers = {}
    replies = []
    for documents in payload:
        found = [(board, hit) for board, row in enumerate(search.apply(documents))
                 for hit in row]
        k = min(_SLOTS, len(found))
        if not k:
            replies.append(())
            continue
        if k not in rankers:
            rankers[k] = dispatch.top(k)
        # Ticket numbers and offsets belong to the current document only.
        captures = tuple(hit.values[1:] for _, hit in found)
        positions = rankers[k].apply(captures)
        winners = map(found.__getitem__, positions)
        replies.append(tuple((board, *hit.spans[0], hit.values[0]) for board, hit in winners))
    return tuple(replies)
