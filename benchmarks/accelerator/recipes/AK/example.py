"""Choose and letter the station cards on a model railway club's desk."""

from collections import Counter
from random import Random


def label():
    return "Model railway timetable and platform cards"


# Printed station codes, long names and alternate short nameplates.
_STATIONS = (
    ("MIL", "Mill Gate", "Mill Gt"),
    ("PON", "Pond Road", "Pond Rd"),
    ("ELM", "Elm Green", "Elm Gn"),
    ("OAK", "Oak Junction", "Oak Jct"),
    ("HIL", "Hill Street", "Hill St"),
    ("FEN", "Fen Bridge", "Fen Br"),
    ("MEA", "Meadow Park", "Meadow Pk"),
    ("WES", "West Quay", "W Quay"),
    ("BAY", "Bay Pier", "Bay Pr"),
    ("LOW", "Lower Mill", "Lwr Mill"),
    ("MAR", "Market Lane", "Market Ln"),
    ("ASH", "Ash Square", "Ash Sq"),
    ("CED", "Cedar Halt", "Cedar Hlt"),
    ("EAS", "East Docks", "E Docks"),
    ("RIV", "River End", "Riv End"),
)

_LINES = (
    ("MIL", "PON", "ELM", "OAK", "HIL", "FEN", "MEA", "WES", "BAY"),
    ("LOW", "MAR", "ASH", "OAK", "HIL", "FEN"),
    ("CED", "EAS", "RIV", "FEN", "MEA", "WES", "BAY"),
)


def _train(rng, slot, focus):
    route = focus if focus and rng.randrange(2) else rng.choice(_LINES)
    if slot % 2:
        route = route[::-1]
    parts = ["Train", f"T{slot + 1:03}"]
    for i, code in enumerate(route):
        if i in (0, len(route) - 1) or rng.randrange(4):
            minutes = 480 + 6 * slot + 4 * i
            parts.extend((code, f"{minutes // 60:02}{minutes % 60:02}"))
    return " ".join(parts).encode("ascii") + b"\n"


def _edit(rng, station):
    code, full, short = station
    setting = rng.choice((".label", ".usual", ".temporary"))
    if setting == ".label":
        value = rng.choice((full, short))
    elif setting == ".usual":
        value = rng.randint(1, 3)
    else:
        value = rng.choice((None, 1, 2, 3))
    return code + setting, value


def _session(rng, turnover):
    roster = tuple((code, name, rng.randint(1, 3), None) for code, name, _ in _STATIONS)
    frames = []
    for step in range(20):
        if turnover or step == 0:
            focus = rng.choice(_LINES) if turnover else None
            trains = [_train(rng, i, focus) for i in range(90)]
        elif step % 4:
            slot = rng.randrange(len(trains))
            trains[slot] = _train(rng, slot, None)
        stations = _STATIONS if turnover else (rng.choice(_STATIONS),)
        edits = tuple(_edit(rng, row) for row in stations)
        frames.append((b"".join(trains), edits))
    return (roster, 5), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _session(rng, False), "turnover": _session(rng, True)}


def _setup(roster):
    vocabulary = []
    fields = {}
    for code, name, usual, temporary in roster:
        vocabulary.append(code.encode("ascii"))
        fields[code + ".label"] = name
        fields[code + ".usual"] = usual
        fields[code + ".temporary"] = temporary
    return tuple(vocabulary), fields


def _details(code, read):
    platform = read(code + ".temporary") or read(code + ".usual")
    return code, read(code + ".label"), platform


def _card(details):
    code, name, platform = details
    return f"{code}  {name.upper()}  P{platform}"


def direct(payload):
    (roster, k), frames = payload
    vocabulary, fields = _setup(roster)
    read = fields.__getitem__
    ids = range(len(roster))
    replies = []
    for timetable, edits in frames:
        fields.update(edits)
        # Each pair starts with the header word or a station code.
        counts = Counter(timetable.split()[::2])
        busiest = sorted(ids, key=lambda i: counts[vocabulary[i]], reverse=True)[:k]
        replies.append(tuple(_card(_details(roster[i][0], read)) for i in busiest))
    return tuple(replies)


def integrated(engine, payload):
    (roster, k), frames = payload
    vocabulary, fields = _setup(roster)
    calls = engine.words(vocabulary, k)

    def resolve(station_id, read):
        return _details(roster[station_id][0], read)

    signs = engine.watch(resolve, fields).then(_card)
    return tuple(signs.apply(calls.apply(timetable), dict(edits))
                 for timetable, edits in frames)
