"""Print departure slips from successive drafts of a club timetable."""

import random
import re


_STOP = (rb"^STOP ([0-9]{2}):([0-9]{2}) P([1-9]) run=([0-9]{1,2}) "
         rb"dwell=([0-9]{1,2}) ([A-Za-z][A-Za-z ]{0,30})$")
_SIGNS = (
    (b"Mill Lane", b"Flour Mill"), (b"Canal End", b"Canal Wharf"),
    (b"West Halt", b"West Park"), (b"Oak Vale", b"Old Oak Vale"),
    (b"Clay Works", b"Brick Works"), (b"Hill Top", b"Summit"),
    (b"Stone Arch", b"Viaduct"), (b"Port Road", b"Harbour Road"),
)


def label():
    return "Model railway departure slips from timetable revisions"


def _draft(rng, roster):
    route = [(rng.choice(names), rng.randint(3, 7)) for names in _SIGNS]
    sheets = []
    for _, release in roster:
        rows = []
        due = release
        for name, run in route:
            due += run + rng.randint(2, 3)
            rows.append((due, rng.randint(1, 3), run, rng.randint(1, 4), name))
        sheets.append(rows)
    return sheets


def _export(sheets):
    return tuple(b"".join(
        b"STOP %02d:%02d P%d run=%d dwell=%d %s\n"
        % (due // 60, due % 60, platform, run, dwell, name)
        for due, platform, run, dwell, name in rows
    ) for rows in sheets)


def inputs(seed):
    rng = random.Random(seed)
    roster = tuple((b"R%02d" % i, 480 + 15 * i + rng.randrange(4))
                   for i in range(1, 11))
    sheets = _draft(rng, roster)
    local = [_export(sheets)]
    for _ in range(23):
        rows = rng.choice(sheets)
        j = rng.randrange(len(rows))
        due, platform, run, dwell, name = rows[j]
        edit = rng.randrange(3)
        if edit == 0:
            platform = platform % 3 + 1
        elif edit == 1:
            dwell = dwell % 4 + 1
        else:
            due += rng.choice((-1, 1))
        rows[j] = due, platform, run, dwell, name
        local.append(_export(sheets))
    turnover = tuple(_export(_draft(rng, roster)) for _ in range(24))
    return {"local": (roster, tuple(local)), "turnover": (roster, turnover)}


def _minutes(hour, minute):
    return 60 * int(hour) + int(minute)


def _ready(previous, run, dwell):
    return previous + int(run) + int(dwell)


def _slip(train, station, platform, due, departure):
    return b"%s | %s P%s | %02d:%02d (+%d min)" % (
        train, station, platform, departure // 60, departure % 60, departure - due
    )


def direct(payload):
    roster, frames = payload
    stops = re.compile(_STOP, re.MULTILINE)
    replies = []
    for sheets in frames:
        slips = []
        for (train, departure), sheet in zip(roster, sheets):
            for hour, minute, platform, run, dwell, name in stops.findall(sheet):
                due = _minutes(hour, minute)
                departure = max(due, _ready(departure, run, dwell))
                slips.append(_slip(train, name, platform, due, departure))
        replies.append(tuple(slips))
    return tuple(replies)


def _compile(graph, roster, sheets):
    bindings = []
    targets = []
    for (code, release), hits in zip(roster, sheets):
        train = graph.input(code)
        departure = graph.input(release)
        rows = []
        for hit in hits:
            row = tuple(map(graph.input, hit.values[1:]))
            rows.append(row)
            hour, minute, platform, run, dwell, name = row
            due = graph.call(_minutes, hour, minute)
            ready = graph.call(_ready, departure, run, dwell)
            departure = graph.call(max, due, ready)
            targets.append(graph.call(_slip, train, name, platform, due, departure))
        bindings.append(rows)
    return graph.compile(*targets), bindings


def _changes(bindings, previous, current):
    edits = {}
    for rows, before, after in zip(bindings, previous, current):
        if before == after:
            continue
        for row, old, new in zip(rows, before, after):
            if old.values != new.values:
                for i, handle in enumerate(row, 1):
                    if old.values[i] != new.values[i]:
                        edits[handle] = new.values[i]
    return edits


def integrated(engine, payload):
    roster, frames = payload
    search = engine.search(_STOP, re.MULTILINE)
    stream = iter(frames)
    previous = search.apply(next(stream))
    program, bindings = _compile(engine.graph(), roster, previous)
    replies = [program.apply({})]
    for sheets in stream:
        current = search.apply(sheets)
        replies.append(program.apply(_changes(bindings, previous, current)))
        previous = current
    return tuple(replies)
