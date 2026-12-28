"""Pick the proofs that must reach the press first after each board update."""

from functools import cache
from operator import itemgetter
from random import Random


# Trim width and height in mm, copies, printed faces, front lamination.
_MENU = (
    (90, 55, 250, 2, False),
    (90, 55, 500, 2, True),
    (105, 148, 250, 2, True),
    (105, 148, 500, 1, False),
    (148, 210, 200, 2, False),
    (210, 297, 100, 1, False),
)


def label():
    return "Print shop proof queue by latest press start"


def _spec(rng, busy):
    if rng.randrange(5) < (4 if busy else 1):
        return (rng.randint(60, 210), rng.randint(60, 297),
                rng.randrange(25, 1501, 25), rng.randint(1, 2),
                rng.choice((False, True)))
    return rng.choice(_MENU)


def _new(rng, slot, serial, busy):
    return slot, f"P{serial}", 1, rng.randint(2, 48) * 15, _spec(rng, busy)


def _updates(rng, opening, serial, busy):
    board = list(opening)
    frames = []
    for _ in range(24):
        batch = []
        size = rng.randint(54, 84) if busy else rng.randint(21, 25)
        for slot in rng.sample(range(len(board)), size):
            if rng.randrange(5) < (4 if busy else 1):
                row = _new(rng, slot, serial, busy)
                serial += 1
            else:
                _, ticket, proof, pickup, spec = board[slot]
                # Many artwork corrections leave the production plan alone.
                change = rng.randrange(6)
                if change == 0:
                    pickup = rng.randint(2, 48) * 15
                elif change == 1:
                    spec = _spec(rng, busy)
                row = slot, ticket, proof + 1, pickup, spec
            board[slot] = row
            batch.append(row)
        frames.append(tuple(batch))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    serial = rng.randint(10000, 90000)
    opening = tuple(_new(rng, i, serial + i, False) for i in range(128))
    serial += len(opening)
    setup = 6, opening
    return {
        "local": (setup, _updates(rng, opening, serial, False)),
        "turnover": (setup, _updates(rng, opening, serial, True)),
    }


def _minutes(spec):
    width, height, copies, faces, laminate = spec
    # Allow 3 mm bleed on every edge. Pick one orientation for the sheet.
    w, h = width + 6, height + 6
    per_sheet = max((440 // w) * (310 // h), (440 // h) * (310 // w))
    sheets = (copies + per_sheet - 1) // per_sheet
    printing = (sheets * faces + 19) // 20
    trimming = 2 * ((sheets + 99) // 100)
    film = 4 + (sheets + 9) // 10 if laminate else 0
    return 6 + printing + trimming + film


def _slip(row, minutes):
    slot, ticket, proof, pickup, _ = row
    return slot, ticket, proof, pickup - minutes


def direct(payload):
    (k, opening), frames = payload
    minutes = cache(_minutes)  # confined to this invocation
    board = [_slip(row, minutes(row[4])) for row in opening]
    start_time = itemgetter(3)
    replies = []
    for batch in frames:
        for row in batch:
            board[row[0]] = _slip(row, minutes(row[4]))
        # The board stays in slot order, so a stable sort breaks ties by slot.
        replies.append(tuple(sorted(board, key=start_time)[:k]))
    return tuple(replies)


def integrated(engine, payload):
    (k, opening), frames = payload
    project = engine.map(lambda row: _minutes(row[4]), key=itemgetter(4))
    board = list(map(_slip, opening, project.apply(opening)))
    rank = engine.rank(tuple(-slip[3] for slip in board), k)
    replies = []
    for batch in frames:
        replacements = []
        for row, minutes in zip(batch, project.apply(batch)):
            slip = _slip(row, minutes)
            board[row[0]] = slip
            replacements.append((row[0], -slip[3]))
        positions = rank.apply(tuple(replacements))
        replies.append(tuple(board[i] for i in positions))
    return tuple(replies)
