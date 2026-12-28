"""Check the paper layout of a model railway club's departure timetable."""

import random


WIDTH = 24
LINES_PER_SHEET = 60
STATIONS = (
    "Fen End", "Quarry Halt", "Briar Meadow", "Lime Street",
    "Mill Wharf", "North Cutting", "Fox Bridge", "Moss Lane",
    "Canal Siding", "Hill Junction", "Orchard Green", "Pine Gate",
)


def label():
    return "Model railway timetable print preview"


def _stops(rng, trains):
    return [(name, rng.randint(1, 4))
            for _ in range(trains) for name in rng.sample(STATIONS, 4)]


def _export(stops, hour):
    rows = []
    for i, (station, platform) in enumerate(stops):
        h, m = divmod(hour * 60 + 5 * i, 60)
        rows.append(f"{h:02d}:{m:02d} {i // 4 + 1:02d} {station} P{platform}\n")
    return "".join(rows).encode("ascii")


def inputs(seed):
    rng = random.Random(seed)
    stops = _stops(rng, 24)
    local = [_export(stops, 8)]
    for _ in range(4):
        i = rng.randrange(len(stops))
        name, platform = stops[i]
        stops[i] = name, platform % 4 + 1
        local.append(_export(stops, 8))
        stops[i] = rng.choice([s for s in STATIONS if s != name]), stops[i][1]
        local.append(_export(stops, 8))
        local.append(local[-1])  # Poll while the editor is idle.
        train = _stops(rng, 1)
        stops.extend(train)
        full = _export(stops, 8)
        local.extend((full[:-3], full))  # Export caught before the last platform.
        del stops[-4:]
        local.append(_export(stops, 8))

    turnover = tuple(_export(_stops(rng, rng.randint(21, 27)), rng.randint(7, 11))
                     for _ in range(len(local)))
    return {"local": tuple(local), "turnover": turnover}


def _preview(lines, unfinished):
    sheets = (lines + LINES_PER_SHEET - 1) // LINES_PER_SHEET
    if unfinished:
        action = "hold"
    elif not sheets:
        action = "clear"
    elif sheets > 2:
        action = "revise"
    else:
        action = "print"
    return lines, sheets, action


def direct(payload):
    replies = []
    for doc in payload:
        lines = sum((len(row) + WIDTH - 1) // WIDTH for row in doc.split(b"\n"))
        replies.append(_preview(lines, bool(doc) and not doc.endswith(b"\n")))
    return tuple(replies)


def integrated(engine, payload):
    # State zero means a fresh row. State WIDTH waits for a potential wrap.
    table = []
    weights = []
    start_line = tuple(int(b != 10) for b in range(256))
    no_cost = (0,) * 256
    for column in range(WIDTH + 1):
        row = bytearray([column % WIDTH + 1]) * 256
        row[10] = 0
        table.append(bytes(row))
        weights.append(start_line if column in (0, WIDTH) else no_cost)
    scan = engine.scan(tuple(table), tuple(weights))

    replies = []
    old = None
    for doc in payload:
        if old is None:
            column, lines = scan.apply(doc)
        else:
            a, b, p, q = engine.bounds(old, doc)
            column, lines = scan.edit(a, b, doc[p:q])
        replies.append(_preview(lines, column != 0))
        old = doc
    return tuple(replies)
