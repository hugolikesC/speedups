"""Pick the next material requests for a shared workshop session."""

from random import Random


_BINS = ("W-rail", "E-rail", "W-panel", "E-panel",
         "W-block", "E-block", "W-dowel", "E-dowel")
_PACK = (2, 2, 2, 2, 4, 4, 6, 6)
_TOOLS = ("saw", "sander", "drill", "bench")
_FIELDS = _BINS + _TOOLS
_CLOSE = 120
_BOARD = 5


def label():
    return "Workshop picking lists from bin movements and tool bookings"


def _scan(log):
    # Each uppercase scan receives a piece, each lowercase scan issues one.
    return tuple(log.count(code) - log.count(code + 32) for code in b"ABCDEFGH")


def _merge(left, right):
    return tuple(a + b for a, b in zip(left, right))


def _packs(balance):
    return tuple(max(0, n) // size for n, size in zip(balance, _PACK))


def _plan(ticket, read):
    material, count, tool, duration = ticket[1]
    near = 2 * material + tool % 2
    local = read(_BINS[near])
    if local >= count:
        here, prep = count, 2 + count
    else:
        remote = read(_BINS[near ^ 1])
        if remote >= count:
            here, prep = 0, 6 + count
        elif local + remote >= count:
            here, prep = local, 9 + count
        else:
            return None
    start = max(prep, read(_TOOLS[tool]))
    if start + duration > _CLOSE:
        return None
    return start, here, count - here


def _priority(plan):
    return 0 if plan is None else (_CLOSE // 5) - plan[0] // 5


def _line(ticket, plan):
    number, (material, _, tool, _) = ticket
    start, here, away = plan
    near = 2 * material + tool % 2
    picks = tuple((_BINS[i], n) for i, n in ((near, here), (near ^ 1, away)) if n)
    return number, _TOOLS[tool], start, picks


def direct(payload):
    replies = []
    for log, bookings, queue in payload:
        packs = _packs(_scan(log))
        read = dict(zip(_FIELDS, packs + bookings)).__getitem__
        feasible = []
        for ticket in queue:
            plan = _plan(ticket, read)
            if plan is not None:
                feasible.append((ticket, plan))
        feasible.sort(key=lambda pair: pair[1][0] // 5)
        lines = tuple(_line(t, p) for t, p in feasible[:_BOARD])
        replies.append((packs, lines))
    return tuple(replies)


def integrated(engine, payload):
    inventory = engine.documents(_scan, _merge).then(_packs)
    # Numbers identify display rows. Only the start minute affects priority.
    board = (engine.watch(_plan, {}, key=lambda ticket: ticket[1])
             .then(_priority, key=lambda plan: None if plan is None else plan[0])
             .top(_BOARD))
    replies = []
    for log, bookings, queue in payload:
        packs = inventory.apply(log)
        fields = dict(zip(_FIELDS, packs + bookings))
        positions = board.apply(queue, fields)
        lines = []
        read = fields.__getitem__
        for i in positions:
            ticket = queue[i]
            plan = _plan(ticket, read)
            if plan is not None:
                lines.append(_line(ticket, plan))
        replies.append((packs, tuple(lines)))
    return tuple(replies)


def _movements(rng, log, pieces, count):
    for _ in range(count):
        i = rng.randrange(len(_BINS))
        if pieces[i] == 0 or (pieces[i] < 5 * _PACK[i] and rng.randrange(2)):
            pieces[i] += 1
            log.append(65 + i)
        else:
            pieces[i] -= 1
            log.append(97 + i)


def _ticket(rng, number):
    request = (rng.randrange(4), rng.randint(1, 4), rng.randrange(4),
               rng.choice((10, 15, 20, 30, 45, 60)))
    return number, request


def _stream(rng, turnover):
    releases = (0, 0, 0, 10, 25, 45, 70, 90, 105)
    frames = []
    serial = 1
    for _ in range(16):
        if not frames or turnover:
            log = bytearray()
            pieces = [0] * len(_BINS)
            _movements(rng, log, pieces, rng.randint(4700, 6100))
            bookings = [rng.choice(releases) for _ in _TOOLS]
            count = rng.randint(48, 70)
            queue = [_ticket(rng, serial + i) for i in range(count)]
            serial += count
        else:
            _movements(rng, log, pieces, rng.randrange(6))
            if rng.randrange(4) == 0:
                # Correct the recorded order of independent bin scans.
                i = rng.randrange(len(log) - 1)
                # The low five bits identify the bin in either letter case.
                if log[i] % 32 != log[i + 1] % 32:
                    log[i], log[i + 1] = log[i + 1], log[i]
            if rng.randrange(3):
                bookings[rng.randrange(len(_TOOLS))] = rng.choice(releases)
            if rng.randrange(4) == 0:
                queue.pop(rng.randrange(len(queue)))
                queue.append(_ticket(rng, serial))
                serial += 1
        frames.append((bytes(log), tuple(bookings), tuple(queue)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
