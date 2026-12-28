"""Prioritize material picking for a community workshop's tool bookings."""

from functools import cache
from operator import itemgetter
from random import Random


# Three stations each for presses, plotters, looms and sewing machines.
_SETUP = (3, 4, 6, 5)
_CREW = 4


def label():
    return "Community workshop material staging for tool bookings"


def _pick_minutes(bins):
    # One round trip along the corridor, one return trip in each used aisle.
    farthest = {}
    units = 0
    for aisle, bay, quantity in bins:
        if bay > farthest.get(aisle, 0):
            farthest[aisle] = bay
        units += quantity
    walk = 16 * max(farthest) + 6 * sum(farthest.values())
    handling = 15 * len(bins) + 4 * units
    return (walk + handling + 59) // 60


def _cards(positions, scores):
    return tuple((pos, -scores[pos]) for pos in positions)


def direct(payload):
    initial, frames = payload
    pick = cache(_pick_minutes)
    scores = [0] * len(initial)
    for pos, station, start, bins in initial:
        scores[pos] = pick(bins) + _SETUP[station // 3] - start

    ids = range(len(scores))
    replies = []
    for edits in frames:
        for pos, station, start, bins in edits:
            scores[pos] = pick(bins) + _SETUP[station // 3] - start
        leaders = sorted(ids, key=scores.__getitem__, reverse=True)[:_CREW]
        replies.append(_cards(leaders, scores))
    return tuple(replies)


def integrated(engine, payload):
    initial, frames = payload
    measure = engine.map(lambda row: _pick_minutes(row[3]), key=itemgetter(3))
    scores = [0] * len(initial)
    for (pos, station, start, _), minutes in zip(initial, measure.apply(initial)):
        scores[pos] = minutes + _SETUP[station // 3] - start
    queue = engine.rank(tuple(scores), _CREW)

    replies = []
    for edits in frames:
        changes = []
        for (pos, station, start, _), minutes in zip(edits, measure.apply(edits)):
            scores[pos] = minutes + _SETUP[station // 3] - start
            changes.append((pos, scores[pos]))
        replies.append(_cards(queue.apply(tuple(changes)), scores))
    return tuple(replies)


def _materials(rng):
    locations = rng.sample(range(72), rng.randint(3, 7))
    return tuple((n // 12 + 1, n % 12 + 1, rng.randint(1, 6)) for n in locations)


def _board(rng, classes):
    if classes:
        projects = tuple(tuple(_materials(rng) for _ in range(4)) for _ in _SETUP)

    def request(pos):
        block, station = divmod(pos, 12)
        start = block * 30 + rng.choice((0, 5, 10))
        bins = rng.choice(projects[station // 3]) if classes else _materials(rng)
        return pos, station, start, bins

    positions = range(20 * 12)
    initial = tuple(request(pos) for pos in positions)
    frames = []
    for _ in range(24):
        count = rng.randint(22, 28) if classes else rng.randint(70, 90)
        frames.append(tuple(request(pos) for pos in rng.sample(positions, count)))
    return initial, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _board(rng, True), "turnover": _board(rng, False)}
