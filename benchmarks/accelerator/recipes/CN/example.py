"""Route a library's pending tickets as its workload report changes."""

from collections import Counter
from itertools import count
from operator import itemgetter
from random import Random


_WINGS = ("North", "South", "East", "West", "Gallery", "Annex")
# Service code, maximum desk job size, specialist destination, ticket text.
_SERVICES = (
    ("label", 24, "Print room", "Print shelf labels"),
    ("hold", 4, "Collections office", "Pull holds"),
    ("room", 12, "Events office", "Book room"),
)
_RELIEF = ("Relief A", "Relief B", "Relief C")


def label():
    return "Library relief desks for shelf labels holds and room bookings"


def _setup():
    rules = {
        f"{service}_{wing}": (limit, wing + " desk", specialist, task)
        for wing in _WINGS
        for service, limit, specialist, task in _SERVICES
    }
    names = tuple(rules)
    vocabulary = tuple(name.encode("ascii") for name in names)

    def route(ticket, read):
        _, queue, size = ticket
        limit, local, specialist, task = rules[queue]
        if size > limit:
            return specialist, task
        return read(queue) or local, task

    return names, vocabulary, route


def _slip(route):
    desk, task = route
    return f"{desk} / {task}"


def direct(payload):
    _, vocabulary, route = _setup()
    replies = []
    for report, tickets in payload:
        counts = Counter(report.split())
        busiest = sorted(vocabulary, key=counts.__getitem__, reverse=True)[:len(_RELIEF)]
        read = dict(zip((word.decode("ascii") for word in busiest), _RELIEF)).get
        replies.append(tuple((t[0], _slip(route(t, read))) for t in tickets))
    return tuple(replies)


def integrated(engine, payload):
    names, vocabulary, route = _setup()
    staffing = engine.words(vocabulary, len(_RELIEF))
    slips = engine.watch(route, dict.fromkeys(names)).then(_slip)
    ticket_id = itemgetter(0)
    previous = ()
    replies = []
    for report, tickets in payload:
        leaders = staffing.apply(report)
        changes = {}
        if leaders != previous:
            # Departing queues revert to local service in this same frame.
            changes = dict.fromkeys(names[i] for i in previous)
            changes.update((names[i], desk) for i, desk in zip(leaders, _RELIEF))
            previous = leaders
        labels = slips.apply(tickets, changes)
        replies.append(tuple(zip(map(ticket_id, tickets), labels)))
    return tuple(replies)


def _stream(rng, turnover):
    names, vocabulary, _ = _setup()
    sizes = {
        "label": (4, 6, 8, 12, 18, 24, 36, 48),
        "hold": (1, 1, 1, 2, 2, 3, 4, 6),
        "room": (2, 3, 4, 6, 8, 10, 12, 16, 20),
    }
    serial = count(1000)

    def issue():
        queue = rng.choice(names)
        units = rng.choice(sizes[queue.partition("_")[0]])
        return next(serial), queue, units

    frames = []
    for step in range(20):
        if step == 0 or turnover:
            ledger = rng.choices(vocabulary, k=rng.randint(320, 420))
            tickets = [issue() for _ in range(rng.randint(42, 64))]
        else:
            # One batch in the ledger was corrected or replaced.
            if rng.randrange(5):
                start = rng.randrange(len(ledger) - 12)
                ledger[start:start + 12] = rng.choices(vocabulary, k=rng.randint(8, 16))
            # A few dispatched slips leave the board as new tickets arrive.
            if rng.randrange(2):
                for slot in rng.sample(range(len(tickets)), rng.randint(1, 4)):
                    tickets[slot] = issue()
        frames.append((b"\n".join(ledger), tuple(tickets)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
