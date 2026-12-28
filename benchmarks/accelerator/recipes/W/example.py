"""Choose the next four scene changes to book for technical rehearsal."""

from operator import add, itemgetter
from random import Random


CODES = "ABCDEFGHIJKLMNOP"
MARKS = (CODES + CODES.lower()).encode("ascii")
LIMIT = 4


def label():
    return "Theatre scene changes needing extra rehearsal time"


def _booking(rng, minutes):
    code = rng.choice(CODES + "..")
    if rng.randrange(4) == 0:
        code = code.lower()
    return code.encode("ascii") * minutes


def _diary(rng):
    # Twelve calls, each with seven bookable hours. Breaks are omitted.
    return bytearray(b"".join(_booking(rng, 30) for _ in range(12 * 14)))


def _snapshots(rng, turnover):
    stage, studio = _diary(rng), _diary(rng)
    frames = [(bytes(stage), bytes(studio))]
    for _ in range(23):
        if turnover:
            stage, studio = _diary(rng), _diary(rng)
        else:
            diary = rng.choice((stage, studio))
            width = rng.randint(1, 4)
            start = 420 * rng.randrange(12) + 15 * rng.randrange(29 - width)
            diary[start:start + 15 * width] = _booking(rng, 15 * width)
        frames.append((bytes(stage), bytes(studio)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    # Running order, target minutes in all, minimum minutes on the stage.
    plan = tuple((code, 15 * rng.randint(23, 43), 15 * rng.randint(8, 21))
                 for code in rng.sample(CODES, len(CODES)))
    return {"local": (plan, _snapshots(rng, False)),
            "turnover": (plan, _snapshots(rng, True))}


def _scan(data):
    return tuple(data.count(mark) for mark in MARKS)


def _merge(left, right):
    return tuple(map(add, left, right))


def _credit(counts):
    # Two tentative minutes count as one, pooled within each venue.
    firm, tentative = counts[:len(CODES)], counts[len(CODES):]
    return tuple(a + b // 2 for a, b in zip(firm, tentative))


def _fields(stage, studio):
    return dict(zip(CODES, zip(stage, studio)))


def _gaps(job, read):
    code, target, minimum = job
    stage, studio = read(code)
    return max(0, target - stage - studio), max(0, minimum - stage)


def _blocks(gaps):
    # A new stage booking can satisfy both requirements at once.
    return (max(gaps) + 14) // 15


def _requests(jobs, fields):
    read = fields.__getitem__
    for job in jobs:
        gaps = _gaps(job, read)
        if gaps != (0, 0):
            yield job[0], _blocks(gaps), (gaps[1] + 14) // 15


def direct(payload):
    plan, frames = payload
    replies = []
    for stage, studio in frames:
        fields = _fields(_credit(_scan(stage)), _credit(_scan(studio)))
        requests = sorted(_requests(plan, fields), key=itemgetter(1), reverse=True)
        replies.append(tuple(requests[:LIMIT]))
    return tuple(replies)


def integrated(engine, payload):
    plan, frames = payload
    stage_book = engine.documents(_scan, _merge).then(_credit)
    studio_book = engine.documents(_scan, _merge).then(_credit)
    queue = engine.watch(_gaps, {}).then(_blocks).top(LIMIT)
    replies = []
    for stage, studio in frames:
        fields = _fields(stage_book.apply(stage), studio_book.apply(studio))
        winners = queue.apply(plan, fields)
        # top returns positions. Expand only those jobs into booking requests.
        replies.append(tuple(_requests((plan[i] for i in winners), fields)))
    return tuple(replies)
