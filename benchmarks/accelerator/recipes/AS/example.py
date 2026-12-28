"""Exhibit setup board for a public garden."""

from operator import add
from random import Random


_STATES = tuple(zip(b"ABCDEF", b"abcdef", b"012345"))
_FIELDS = ("free_A", "free_B", "free_C", "free_D", "free_E", "free_F",
           "press_AB", "press_CD", "press_EF")


def label():
    return "Garden exhibit stand allocation and sign printing priorities"


def _plan(rng):
    # Each zone has 16 rows of display stands with aisles between them.
    plan = bytearray()
    for free, pending, installed in _STATES:
        vacant = rng.randrange(2, 8)
        awaiting = vacant + rng.randrange(4, 20)
        for _ in range(16):
            for col in range(16):
                state = rng.randrange(100)
                plan.append(free if state < vacant else
                            pending if state < awaiting else installed)
                plan.append(ord(".") if col < 15 else ord("\n"))
            plan.extend(b"." * 31 + b"\n")
    return plan


def _revise(plan, rng):
    # The crew revises one stretch of a row on a walk-through.
    row = rng.randrange(96)
    free, pending, installed = _STATES[row // 16]
    start = 64 * row + 2 * rng.randrange(13)
    for pos in range(start, start + 2 * rng.randint(1, 4), 2):
        if plan[pos] == free:
            plan[pos] = pending
        elif plan[pos] == pending:
            plan[pos] = installed
        else:
            plan[pos] = rng.choice((free, pending))


def _ticket(rng, number):
    zone = rng.randrange(6)
    stands = rng.randrange(17)
    signs = rng.randint(1, 24) if not stands or rng.randrange(4) else 0
    return number, zone, stands, signs, rng.randint(20, 100)


def _stream(rng, turnover):
    frames = []
    for frame in range(20):
        first_id = 1000 + 48 * frame
        if not frame or turnover:
            plan = _plan(rng)
            tickets = tuple(_ticket(rng, first_id + i) for i in range(48))
        else:
            _revise(plan, rng)
            if rng.randrange(4) == 0:
                i = rng.randrange(len(tickets))
                tickets = tickets[:i] + (_ticket(rng, first_id),) + tickets[i + 1:]
        frames.append((bytes(plan), tickets))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _scan(plan):
    return tuple(plan.count(code) for code in b"ABCDEFabcdef")


def _merge(left, right):
    return tuple(map(add, left, right))


def _print_minutes(signs):
    return 4 * ((signs + 7) // 8)


def _dashboard(counts):
    # Each press clears the pending signs of two zones in shared sheets.
    return counts[:6] + tuple(_print_minutes(counts[i] + counts[i + 1])
                              for i in (6, 8, 10))


def _late(stands, signs, deadline, free, queue):
    delivery = 6 * max(0, stands - free)
    printing = queue + _print_minutes(signs) if signs else 0
    return max(delivery, printing) + 3 * stands + signs - deadline


def _priority(minutes_late):
    return (minutes_late + 4) // 5


def _watched(ticket, read):
    _, zone, stands, signs, deadline = ticket
    free = read(_FIELDS[zone]) if stands else 0
    queue = read(_FIELDS[6 + zone // 2]) if signs else 0
    return _late(stands, signs, deadline, free, queue)


def direct(payload):
    replies = []
    for plan, tickets in payload:
        dashboard = _dashboard(_scan(plan))

        def score(ticket):
            _, zone, stands, signs, deadline = ticket
            return _priority(_late(stands, signs, deadline, dashboard[zone],
                                   dashboard[6 + zone // 2]))

        leaders = sorted(tickets, key=score, reverse=True)[:5]
        replies.append((dashboard, tuple(ticket[0] for ticket in leaders)))
    return tuple(replies)


def integrated(engine, payload):
    capacity = engine.documents(_scan, _merge).then(_dashboard)
    board = engine.watch(_watched, dict.fromkeys(_FIELDS, 0)).then(_priority).top(5)
    replies = []
    for plan, tickets in payload:
        dashboard = capacity.apply(plan)
        winners = board.apply(tickets, dict(zip(_FIELDS, dashboard)))
        replies.append((dashboard, tuple(tickets[i][0] for i in winners)))
    return tuple(replies)
