"""Preview label printing and exhibit rail allocation in a public garden."""

from random import Random


_EXHIBITS = ("Fern Walk", "Rose Court", "Palm House", "Herb Border",
             "Iris Pool", "Lily Terrace", "Grass Gallery", "Orchid Hall")
_RAILS = ("arch", "patio", "east", "west", "pond", "plaza", "lawn", "gate", "deck")
_COLOURS = (b"Gold", b"Amber", b"Indigo", b"Silver", b"Emerald", b"Blue", b"Copper")
_MOTIFS = (b"Spiral", b"Lantern", b"Wave", b"Star", b"Mosaic", b"Stripe", b"Fan")


def label():
    return "Garden exhibit label printing and rail allocation"


def _title(rng):
    return rng.choice(_COLOURS) + b" " + rng.choice(_MOTIFS)


def _caption(rng, exhibit, number):
    return b"%s %02d\t%s" % (exhibit.encode("ascii"), number, _title(rng))


def _sheet(rng, exhibit):
    return b"\n".join(_caption(rng, exhibit, i) for i in range(1, rng.randint(74, 94) + 1))


def _resources(rng):
    return (tuple((rail, 100 * rng.randint(110, 170)) for rail in _RAILS)
            + tuple((rail + "_extra", 100 * rng.randint(0, 40)) for rail in _RAILS)
            + (("loaded", 100 * rng.randint(120, 160)), ("spare", 100 * rng.randint(150, 180))))


def _revision(rng, exhibit, sheet):
    kind = rng.randrange(6)
    if kind == 0:
        extra = _caption(rng, exhibit, sheet.count(b"\n") + 2)
        return exhibit, len(sheet), len(sheet), b"\n" + extra
    if kind == 1:
        return exhibit, sheet.rindex(b"\n"), len(sheet), b""
    rows = sheet.split(b"\n")
    i = rng.randrange(len(rows))
    start = sum(map(len, rows[:i])) + i
    tab = start + rows[i].index(b"\t")
    if kind == 2:
        return exhibit, tab, tab + 1, b" \t "
    return exhibit, tab + 1, start + len(rows[i]), _title(rng)


def _stream(rng, turnover):
    sheets = {name: _sheet(rng, name) for name in _EXHIBITS}
    setup = tuple(sheets.items()), _resources(rng)
    board = tuple((name, rail) for name in _EXHIBITS for rail in _RAILS)
    frames = [((), (), board)]
    for step in range(1, 18):
        if turnover:
            edits = tuple((name, 0, len(sheets[name]), _sheet(rng, name))
                          for name in rng.sample(_EXHIBITS, 3))
            supplies = _resources(rng)
            rails = rng.sample(_RAILS, 6)
            plans = tuple((name, rail) for name in _EXHIBITS for rail in rails)
        else:
            name = rng.choice(_EXHIBITS)
            edits = (_revision(rng, name, sheets[name]),)
            supplies = (rng.choice(_resources(rng)),) if step % 3 == 0 else ()
            plans = board
        for name, a, b, patch in edits:
            old = sheets[name]
            sheets[name] = old[:a] + patch + old[b:]
        frames.append((edits, supplies, plans))
    return setup, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _plan(item, read):
    exhibit, rail = item
    length = read(exhibit)
    if not length:
        return 0, 0, "empty"
    extra = max(0, length - read(rail))
    if extra and extra > read(rail + "_extra"):
        return length, extra, "rail short"
    if length <= read("loaded"):
        return length, extra, "loaded"
    if length <= read("spare"):
        return length, extra, "spare"
    return length, extra, "roll short"


def _measure(sheet):
    cells = 0
    for row in sheet.split(b"\n"):
        text = b" ".join(row.split())
        if text:
            cells += len(text) + 2
    return 6 * cells


def direct(payload):
    (files, supplies), frames = payload
    sheets = dict(files)
    fields = dict(supplies)
    fields.update((name, _measure(sheet)) for name, sheet in files)
    read = fields.__getitem__
    answers = []
    for edits, changes, plans in frames:
        fields.update(changes)
        for name, a, b, patch in edits:
            old = sheets[name]
            sheets[name] = old[:a] + patch + old[b:]
            fields[name] = _measure(sheets[name])
        answers.append(tuple(_plan(item, read) for item in plans))
    return tuple(answers)


def _printer():
    # 0 before text, 1 after a glyph, 2 holding one possible interior space.
    table, weights = [], []
    for state in range(3):
        row = bytearray([1]) * 256
        cost = [2 if state == 2 else 1] * 256
        row[9] = row[32] = 2 if state else 0
        cost[9] = cost[32] = 0
        row[10] = 0
        cost[10] = 2 if state else 0
        table.append(bytes(row))
        weights.append(tuple(cost))
    return tuple(table), tuple(weights)


def _finish(result):
    state, cells = result
    return 6 * (cells + (2 if state else 0))


def integrated(engine, payload):
    (files, supplies), frames = payload
    table, weights = _printer()
    fields = dict(supplies)
    scans = {}
    for name, sheet in files:
        scans[name] = engine.scan(table, weights)
        fields[name] = _finish(scans[name].apply(sheet))
    board = engine.watch(_plan, fields)
    answers = []
    for edits, changes, plans in frames:
        updates = dict(changes)
        for name, a, b, patch in edits:
            updates[name] = _finish(scans[name].edit(a, b, patch))
        answers.append(board.apply(plans, updates))
    return tuple(answers)
