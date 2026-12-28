"""Keep a workshop pick list current as request logs and bookings change."""

from random import Random


def label():
    return "Workshop material requests and booked tool slots"


_MARK = b"[ ] "
_STATIONS = (
    ("card", "scorer"), ("felt", "press"), ("cork", "punch"),
    ("cloth", "stitcher"), ("vinyl", "plotter"), ("wire", "bender"),
    ("leather", "embosser"), ("paper", "trimmer"), ("foil", "roller"),
    ("ply", "saw"), ("clay", "wheel"), ("thread", "winder"),
)


def _page(rng):
    batch = rng.randrange(1000, 10000)
    closed = 96 - rng.randrange(13)
    lines = ["Queue key [ ] open [x] packed\n"]
    for i in range(96):
        flag = "x" if i < closed else " "
        project = rng.choice(("sample kit", "display", "signage", "open day"))
        lines.append(f"[{flag}] batch {batch}-{i:02d} / bench {rng.randrange(1, 9)} / {project}\n")
    return "".join(lines).encode("ascii")


def _supplies(rng, i):
    name, tool = _STATIONS[i]
    slots = tuple(sorted(rng.sample(range(540, 1020, 30), rng.randrange(13))))
    return ((name + "/tool", (tool, slots)),
            (name + "/home", (f"A{i + 1}-{rng.randrange(1, 5)}", rng.randrange(9))),
            (name + "/extra", (f"B{i + 1}-{rng.randrange(1, 5)}", rng.randrange(7))))


def _history(rng, turnover):
    stations = range(len(_STATIONS))
    pages = tuple((name, _page(rng)) for name, _ in _STATIONS)
    supplies = tuple(pair for i in stations for pair in _supplies(rng, i))
    lengths = {name: len(page) for name, page in pages}
    frames = []
    if turnover:
        for _ in range(16):
            # Two stations start fresh batches and replace their reservations.
            edits, changes = [], []
            for i in rng.sample(stations, 2):
                name = _STATIONS[i][0]
                page = _page(rng)
                edits.append((name, 0, lengths[name], page))
                lengths[name] = len(page)
                changes.extend(_supplies(rng, i))
            frames.append((tuple(edits), tuple(changes)))
    else:
        for _ in range(4):
            # Type a request, submit it, adjust supplies, then pack or cancel.
            i = rng.choice(stations)
            name = _STATIONS[i][0]
            start = lengths[name]
            line = f"[ ] walk-in batch {rng.randrange(1000, 10000)}".encode("ascii")
            end = start + len(line)
            frames.append((((name, start, start, line),), ()))
            frames.append((((name, end, end, b"\n"),), ()))
            frames.append(((), (rng.choice(_supplies(rng, i)),)))
            if rng.randrange(2):
                edit = name, start + 1, start + 2, b"x"
                lengths[name] = end + 1
            else:
                edit = name, start, end + 1, b""
            frames.append(((edit,), ()))
    return (pages, supplies), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _history(rng, False), "turnover": _history(rng, True)}


def _card(name, read):
    demand, draft = read(name)
    if not demand:
        return name, 0, draft, (), None, 0, 0
    tool, slots = read(name + "/tool")
    booked = min(demand, len(slots))
    left = booked
    picks = ()
    for suffix in ("/home", "/extra"):
        if not left:
            break
        location, stock = read(name + suffix)
        take = min(stock, left)
        if take:
            picks += ((location, take),)
            left -= take
    used = booked - left
    booking = (tool, slots[:used]) if used else None
    return name, demand, draft, picks, booking, demand - booked, left


def _count(page):
    # Tokens anywhere except column zero are ordinary text.
    draft = page.startswith(_MARK, page.rfind(b"\n") + 1)
    opened = page.count(b"\n[ ] ") + page.startswith(_MARK)
    return opened - draft, draft


def direct(payload):
    (pages, supplies), frames = payload
    current = dict(pages)
    fields = dict(supplies)
    fields.update((name, _count(page)) for name, page in pages)
    read = fields.__getitem__
    replies = []
    for edits, changes in frames:
        fields.update(changes)
        for name, start, end, replacement in edits:
            old = current[name]
            page = current[name] = old[:start] + replacement + old[end:]
            fields[name] = _count(page)
        replies.append(tuple(_card(name, read) for name in current))
    return tuple(replies)


def _rules():
    # States 0..3 track a marker prefix. State 4 awaits a terminating LF
    # for an open request. State 5 ignores the rest of an unrelated line.
    active = len(_MARK)
    table, weights = [], []
    zero = (0,) * 256
    for state in range(active + 2):
        row = bytearray([active if state == active else active + 1]) * 256
        row[10] = 0
        if state < active:
            row[_MARK[state]] = state + 1
        table.append(bytes(row))
        weights.append(zero if state != active else zero[:10] + (1,) + zero[11:])
    return tuple(table), tuple(weights)


def integrated(engine, payload):
    (pages, supplies), frames = payload
    table, weights = _rules()
    logs = {}
    fields = dict(supplies)
    for name, page in pages:
        log = logs[name] = engine.scan(table, weights)
        state, count = log.apply(page)
        fields[name] = count, state == len(_MARK)
    board = engine.watch(_card, fields)
    order = tuple(logs)
    replies = []
    for edits, changes in frames:
        delta = dict(changes)
        for name, start, end, replacement in edits:
            state, count = logs[name].edit(start, end, replacement)
            delta[name] = count, state == len(_MARK)
        replies.append(board.apply(order, delta))
    return tuple(replies)
