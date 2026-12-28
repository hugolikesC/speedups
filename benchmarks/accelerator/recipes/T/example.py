"""Turn workshop register snapshots into pick and booking instructions."""

from random import Random


_MATERIALS = (b"plywood", b"cork", b"felt", b"canvas", b"vinyl", b"birch",
              b"card", b"acrylic", b"pine", b"oak", b"linen", b"paper",
              b"leather", b"wire", b"clay", b"bamboo")
_SESSIONS = tuple(tool + b"-" + day for tool in
                  (b"press", b"loom", b"plotter", b"lathe", b"cutter", b"kiln",
                   b"sander", b"printer")
                  for day in (b"Mon", b"Tue", b"Wed", b"Thu", b"Fri", b"Sat"))
_BOOK = 2 * len(_MATERIALS)
_CARD = _BOOK + len(_SESSIONS)
_LIMIT = 200
_PICK = 6 * len(_MATERIALS)


def label():
    return "Workshop material picks and tool bookings"


def _entry(line):
    kind, number, value = line.split(b" ", 2)
    base = 0 if kind == b"bin" else _BOOK if kind == b"booking" else _CARD
    return base + int(number), value


def _scan(data):
    # Only records between two newlines are complete in an arbitrary block.
    rows = data.split(b"\n")
    if len(rows) == 1:
        return data, (), None
    return rows[0], tuple(map(_entry, rows[1:-1])), rows[-1]


def _merge(left, right):
    head, body, end = left
    first, more, tail = right
    if end is None:
        return head + first, more, tail
    if tail is None:
        return head, body, end + first
    return head, body + (_entry(end + first),) + more, tail


def _register(summary):
    first, entries, tail = summary
    values = [None] * (_CARD + _LIMIT)
    if first:
        i, value = _entry(first)
        values[i] = value
    for i, value in entries:
        values[i] = value
    if tail:
        i, value = _entry(tail)
        values[i] = value
    return tuple(values)


def _locate(q, read):
    material, offset = divmod(q, 6)
    primary = 2 * material
    for i in (primary, primary + 1):
        row = read(i)
        if row is not None:
            name, units = row.split()
            if int(units) >= offset + 1:
                return name
    return None


def _instruction(card, read, ask=None):
    row = read(_CARD + card)
    if row is None or row == b"-":
        return b"closed"
    material, units, session = map(int, row.split())
    query = 6 * material + units - 1
    location = _locate(query, read) if ask is None else ask(query)
    if location is None:
        return b"restock " + _MATERIALS[material]
    if session >= 0:
        owner = read(_BOOK + session)
        if owner is None or owner == b"-":
            return b"book " + _SESSIONS[session]
        if int(owner) != card:
            return b"wait for " + _SESSIONS[session]
    return b"pick %d %s from %s" % (units, _MATERIALS[material], location)


def _compute(q, read, ask):
    if q < _PICK:
        return _locate(q, read)
    return _instruction(q - _PICK, read, ask)


def direct(payload):
    replies = []
    for data, cards in payload:
        values = [None] * (_CARD + _LIMIT)
        for line in data.splitlines():
            i, value = _entry(line)
            values[i] = value
        read = values.__getitem__
        replies.append(tuple(_instruction(card, read) for card in cards))
    return tuple(replies)


def integrated(engine, payload):
    register = engine.documents(_scan, _merge).then(_register)
    previous = None
    replies = []
    for data, cards in payload:
        current = register.apply(data)
        if previous is None:
            desk = engine.queries(current, _PICK + _LIMIT, _compute)
            edits = {}
        else:
            edits = {i: v for i, v in enumerate(current) if previous[i] != v}
        requests = tuple(_PICK + card for card in cards)
        replies.append(desk.apply(edits, requests))
        previous = current
    return tuple(replies)


def _stream(rng, turnover):
    def stock(i):
        aisle = rng.choice((b"A", b"B")) if i % 2 == 0 else rng.choice((b"C", b"D"))
        return b"bin %d %s%02d %d" % (i, aisle, i // 2, rng.randrange(10))

    def request(i, session):
        return b"request %d %d %d %d" % (i, rng.randrange(len(_MATERIALS)),
                                         rng.randint(1, 6), session)

    def booking(i, queue):
        owner = b"%d" % rng.choice(queue) if queue and rng.random() < .8 else b"-"
        return b"booking %d %s" % (i, owner)

    frames = []
    for step in range(18):
        if step == 0 or turnover:
            queues = [[] for _ in _SESSIONS]
            sessions = []
            rows = [stock(i) for i in range(_BOOK)]
            for i in range(rng.randint(170, _LIMIT)):
                slot = rng.randrange(len(queues)) if rng.random() < .6 else -1
                if slot >= 0:
                    queues[slot].append(i)
                sessions.append(slot)
                rows.append(request(i, slot))
            rows.extend(booking(i, queue) for i, queue in enumerate(queues))
            cards = rng.sample(range(len(sessions)), 40)
        else:
            # Saved revisions append changes, leaving earlier records intact.
            for _ in range(rng.randint(1, 4)):
                card = rng.choice(cards)
                slot = sessions[card]
                kind = rng.randrange(3)
                if kind == 0:
                    rows.append(stock(rng.randrange(_BOOK)))
                elif kind == 1 and slot >= 0:
                    rows.append(booking(slot, queues[slot]))
                else:
                    rows.append(request(card, slot))
            if rng.random() < .4:
                cards.pop(0)
                cards.append(rng.choice([i for i in range(len(sessions)) if i not in cards]))
        frames.append((b"\n".join(rows) + b"\n", tuple(cards)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
