"""Propose rehearsal windows for the most frequent scene changes."""

from collections import Counter
from random import Random


# Cue tag, department and minutes needed for one practice run.
_MOVES = (
    (b"BENCH", "props", 10),
    (b"ARCH", "deck", 15),
    (b"CITY_DROP", "fly", 15),
    (b"CAFE_SET", "props", 10),
    (b"BRIDGE", "deck", 20),
    (b"GARDEN_DROP", "fly", 10),
    (b"CLOCK", "props", 5),
    (b"STAIR_UNIT", "deck", 20),
    (b"SKY_CLOTH", "fly", 10),
    (b"MARKET_CART", "props", 15),
    (b"DOOR_FLAT", "deck", 15),
    (b"WINDOW_FRAME", "fly", 15),
    (b"LANTERNS", "props", 5),
    (b"PLATFORM", "deck", 10),
    (b"BACK_WALL", "fly", 20),
)
_RESOURCES = ("stage", "props", "deck", "fly")
_OPEN, _CLOSE = 18 * 60, 21 * 60
_SHORTLIST = 4


def label():
    return "Rehearsal slots for frequent theatre scene changes"


def _window(index, read):
    """First simultaneous gap in the stage and department bookings."""
    _, crew, minutes = _MOVES[index]
    start = _OPEN
    for begin, end in sorted(read("stage") + read(crew)):
        if start + minutes <= begin:
            break
        if end > start:
            start = end
    if start + minutes <= _CLOSE:
        return start, start + minutes
    return None


def _display(window):
    if window is None:
        return "defer"
    start, end = window
    return f"{start // 60:02d}:{start % 60:02d}-{end // 60:02d}:{end % 60:02d}"


def _board(requests, slots):
    return tuple((_MOVES[i][0], _MOVES[i][1], slot)
                 for i, slot in zip(requests, slots))


def direct(payload):
    initial, frames = payload
    calendar = dict(initial)
    read = calendar.__getitem__
    identifiers = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
    separators = bytes(i if i in identifiers else 32 for i in range(256))
    ids = range(len(_MOVES))
    replies = []
    for sheet, changes in frames:
        calendar.update(changes)
        # No cue tag starts with a digit, so digit-led runs cannot match.
        counts = Counter(sheet.translate(separators).split())
        order = sorted(ids, key=lambda i: counts[_MOVES[i][0]], reverse=True)
        requests = order[:_SHORTLIST]
        slots = (_display(_window(i, read)) for i in requests)
        replies.append(_board(requests, slots))
    return tuple(replies)


def integrated(engine, payload):
    initial, frames = payload
    vocabulary = tuple(move[0] for move in _MOVES)
    frequency = engine.words(vocabulary, _SHORTLIST)
    planner = engine.watch(_window, dict(initial)).then(_display)
    replies = []
    for sheet, changes in frames:
        requests = frequency.apply(sheet)
        slots = planner.apply(requests, dict(changes))
        replies.append(_board(requests, slots))
    return tuple(replies)


def _bookings(rng):
    edges = sorted(rng.sample(range(_OPEN, _CLOSE + 1, 5), 8))
    return tuple(zip(edges[::2], edges[1::2]))


def _scene(rng, number, stock):
    moves = rng.sample(stock, rng.randint(5, 8))
    lines = [b"Scene %02d - change cues\n" % number]
    for cue, (tag, _, _) in enumerate(moves, 1):
        action = rng.choice((b"preset", b"strike", b"reposition"))
        mark = rng.choice((b"on bell", b"after exit", b"under blackout", b"on fade"))
        lines.append(b"  Q%02d [%s] %s %s\n" % (cue, tag, action, mark))
    return b"".join(lines)


def _stream(rng, turnover):
    initial = tuple((name, _bookings(rng)) for name in _RESOURCES)
    frames = []
    for revision in range(18):
        if revision == 0 or turnover:
            stock = rng.sample(_MOVES, rng.randint(8, len(_MOVES)))
            pages = [_scene(rng, i + 1, stock) for i in range(rng.randint(13, 18))]
            changed = _RESOURCES if revision else ()
        else:
            if rng.randrange(4):
                i = rng.randrange(len(pages))
                pages[i] = _scene(rng, i + 1, stock)
                changed = rng.sample(_RESOURCES, rng.randrange(2))
            else:
                changed = (rng.choice(_RESOURCES),)
        bookings = tuple((name, _bookings(rng)) for name in changed)
        frames.append((b"\n".join(pages), bookings))
    return initial, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
