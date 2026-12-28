"""Plan a round of work from a complete library dispatch board."""

from random import Random


# Each desk has three ticket codes in order of priority.
_CODES = b"ABCDEFGHIJKLMNOPQRSTUVWX"
_EMPTY = ord(".")
_ROOM = 15
_HOLD = 5


def label():
    return "Library desk rounds for room bookings holds and shelf labels"


def _frames(rng, local):
    snapshots = []
    for step in range(18):
        if not step or not local:
            # A fresh queue export for the next round. Ticket slots can hold
            # any job, and slot order conveys no information about priority.
            board = bytearray(b"." * 8192)
            jobs = []
            for j, code in enumerate(_CODES):
                jobs.extend([code] * rng.randint(0, (5, 16, 40)[j % 3]))
            active = rng.sample(range(len(board)), len(jobs))
            for slot, code in zip(active, jobs):
                board[slot] = code
        else:
            # A poll can include arrivals, completions or no activity.
            for _ in range(rng.randrange(4)):
                if active and rng.randrange(2):
                    slot = active.pop(rng.randrange(len(active)))
                    board[slot] = _EMPTY
                else:
                    slot = board.find(b".", rng.randrange(len(board)))
                    if slot < 0:
                        slot = board.index(b".")
                    active.append(slot)
                    board[slot] = rng.choice(_CODES)
        snapshots.append(bytes(board))
    return tuple(snapshots)


def inputs(seed):
    rng = Random(seed)
    minutes = tuple(rng.choice((45, 50, 60, 75, 90)) for _ in range(len(_CODES) // 3))
    return {"local": (minutes, _frames(rng, True)),
            "turnover": (minutes, _frames(rng, False))}


def direct(payload):
    minutes, frames = payload
    replies = []
    for data in frames:
        counts = []
        for desk, left in enumerate(minutes):
            base = 3 * desk
            rooms = min(left // _ROOM, data.count(_CODES[base]))
            left -= rooms * _ROOM
            holds = min(left // _HOLD, data.count(_CODES[base + 1])) if left >= _HOLD else 0
            left -= holds * _HOLD
            labels = min(left, data.count(_CODES[base + 2])) if left else 0
            counts.extend((rooms, holds, labels))
        replies.append(tuple(counts))
    return tuple(replies)


def _scan(data, codes):
    return tuple(data.count(code) for code in codes)


def _merge(left, right):
    return tuple(a + b for a, b in zip(left, right))


def integrated(engine, payload):
    minutes, frames = payload
    codes = _CODES[:3 * len(minutes)]
    documents = engine.documents(lambda data: _scan(data, codes), _merge)
    requests = tuple(range(len(codes)))

    def compute(q, read, ask):
        desk, kind = divmod(q, 3)
        left = minutes[desk]
        if kind == 0:
            return min(left // _ROOM, read(q))
        left -= _ROOM * ask(3 * desk)
        if kind == 1:
            return min(left // _HOLD, read(q)) if left >= _HOLD else 0
        if left >= _HOLD:
            left -= _HOLD * ask(q - 1)
        return min(left, read(q)) if left else 0

    previous = documents.apply(frames[0])
    plan = engine.queries(previous, len(codes), compute)
    replies = [plan.apply({}, requests)]
    for frame in frames[1:]:
        current = documents.apply(frame)
        edits = {i: n for i, n in enumerate(current) if n != previous[i]}
        replies.append(plan.apply(edits, requests))
        previous = current
    return tuple(replies)
