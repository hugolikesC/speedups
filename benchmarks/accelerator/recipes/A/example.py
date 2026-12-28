"""Dispatch the next three print runs using the latest approved separations."""

from heapq import nlargest
from random import Random

_PICKS = 3
_MASTERS = ("P1", "P2", "P3", "P4", "P5", "P6")
_WIDTH, _HEIGHT = 80, 64


def label():
    return "Dispatch print jobs from the latest two-ink proofs"


def _scan(proof):
    # Each byte represents one tile. X places ink on both plates.
    overlap = proof.count(b"X")
    return len(proof), proof.count(b"K") + overlap, proof.count(b"S") + overlap, overlap


def _merge(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3]


def _plan(counts):
    tiles, black, spot, overlap = counts
    passes = int(black > 0) + int(spot > 0)
    extra = (6 if overlap else 0) + (4 if 2 * (black + spot) > tiles else 0)
    return passes, extra


def _latest_start(ticket, read):
    _, front, back, sheets, pickup = ticket
    passes, extra = read(front)
    if back is not None:
        more, delay = read(back)
        passes += more
        extra += delay + 2  # turn the stack
    return pickup - passes * (4 + (sheets + 39) // 40) - extra


def _priority(start):
    return -(start // 5)


def _dispatch(tickets, revisions):
    # A revision can change the print file without affecting its rank.
    return tuple((number, (front, revisions[front]),
                  None if back is None else (back, revisions[back]), sheets, pickup)
                 for number, front, back, sheets, pickup in tickets)


def direct(payload):
    plans, revisions = {}, {}
    read = plans.__getitem__

    def priority(ticket):
        return _priority(_latest_start(ticket, read))

    replies = []
    for releases, queue in payload:
        for name, version, proof in releases:
            plans[name] = _plan(_scan(proof))
            revisions[name] = version
        chosen = nlargest(_PICKS, queue, key=priority)
        replies.append(_dispatch(chosen, revisions))
    return tuple(replies)


def integrated(engine, payload):
    documents, revisions = {}, {}
    # Ticket numbers distinguish print runs but never affect their duration.
    board = (engine.watch(_latest_start, {}, key=lambda ticket: ticket[1:])
             .then(_priority).top(_PICKS))
    replies = []
    for releases, queue in payload:
        changes = {}
        for name, version, proof in releases:
            if name not in documents:
                documents[name] = engine.documents(_scan, _merge).then(_plan)
            changes[name] = documents[name].apply(proof)
            revisions[name] = version
        positions = board.apply(queue, changes)
        replies.append(_dispatch((queue[i] for i in positions), revisions))
    return tuple(replies)


def _layout(rng):
    """A solid title panel and lines of black type on a tiled preview."""
    pixels = bytearray(b"." * (_WIDTH * _HEIGHT))
    height = rng.randint(8, 24)
    color = rng.choice((b"K", b"S", b"X"))
    panel = (color * (_WIDTH - 8)).center(_WIDTH, b".")
    pixels[3 * _WIDTH:(3 + height) * _WIDTH] = panel * height
    for y in range(6 + height, _HEIGHT - 3, 3):
        start = y * _WIDTH + 4
        length = rng.randint(26, _WIDTH - 8)
        pixels[start:start + length] = b"K" * length
    return bytes(pixels)


def _retouch(rng, previous):
    # Replace a line in the lower part of the design with a new imprint.
    start = rng.randrange(_HEIGHT // 2, _HEIGHT - 2) * _WIDTH
    mark = rng.choice((b"K", b"S", b"X")) * rng.randint(8, _WIDTH - 8)
    return previous[:start] + mark.center(_WIDTH, b".") + previous[start + _WIDTH:]


def _ticket(rng, number):
    front = rng.choice(_MASTERS)
    back = rng.choice(_MASTERS) if rng.randrange(4) == 0 else None
    sheets = rng.choice((25, 40, 60, 80, 100, 125, 200))
    return number, front, back, sheets, 5 * rng.randint(6, 84)


def _stream(rng, turnover):
    masters, versions = {}, {}
    frames = []
    next_number = 1
    for turn in range(16):
        if turn == 0:
            names = _MASTERS
        elif turnover:
            names = rng.sample(_MASTERS, 2)
        else:
            names = (rng.choice(_MASTERS),)

        releases = []
        for name in names:
            if turn == 0 or turnover:
                proof = _layout(rng)
            else:
                proof = _retouch(rng, masters[name])
            masters[name] = proof
            versions[name] = versions.get(name, 0) + 1
            releases.append((name, versions[name], proof))

        if turn == 0 or turnover:
            size = rng.randint(32, 38)
            queue = [_ticket(rng, i) for i in range(next_number, next_number + size)]
            next_number += size
        else:
            queue[rng.randrange(len(queue))] = _ticket(rng, next_number)
            next_number += 1
        frames.append((tuple(releases), tuple(queue)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
