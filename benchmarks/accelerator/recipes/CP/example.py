"""Rank library service orders using desk and equipment availability."""

from heapq import nlargest
from random import Random


def label():
    return "Public library work orders by projected lateness"


def _crew(staff, returns):
    return (returns + staff - 1) // staff


def _labels(labels):
    return 2 * ((labels + 11) // 12)


def _holds(books):
    return 2 * books


def _rooms(kits):
    return 5 * kits


_SERVICE = (_labels, _holds, _rooms)


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def desk():
        return 1 + pick(5), pick(36), pick(97), pick(13), pick(6)

    desks = tuple(desk() for _ in range(20))
    orders = []
    for _ in range(900 + pick(201)):
        service = (0, 0, 1, 1, 1, 1, 1, 2)[pick(8)]
        units = 1 + pick((48, 5, 3)[service])
        orders.append((pick(len(desks)), service, units, 5 * (1 + pick(48))))
    setup = (12, desks, tuple(orders))

    # A supervisor revises the conditions at a single desk.
    local = [()]
    for _ in range(23):
        site = pick(len(desks))
        counts = desk()
        field = pick(5)
        edits = [(site, field, counts[field])]
        if pick(3) == 0:
            second = (field + 1 + pick(4)) % 5
            edits.append((site, second, counts[second]))
        local.append(tuple(edits))

    # A shift planner imports alternative forecasts for the whole system.
    turnover = [()]
    for _ in range(23):
        turnover.append(tuple((site, column, value)
                              for site in range(len(desks))
                              for column, value in enumerate(desk())))
    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}


def _tickets(orders):
    # Each desk has three independent service lines sharing one crew.
    prepared = []
    for site, service, units, due in orders:
        minutes = _SERVICE[service](units)
        prepared.append((3 * site + service, minutes, minutes - due + 9))
    return prepared


def _display(ids, tickets, waits, scores):
    return tuple((i, waits[tickets[i][0]] + tickets[i][1], scores[i]) for i in ids)


def direct(payload):
    (k, desks, orders), frames = payload
    current = [list(desk) for desk in desks]
    tickets = _tickets(orders)
    ids = range(len(tickets))
    replies = []
    for edits in frames:
        for site, column, value in edits:
            current[site][column] = value
        waits = []
        for staff, returns, labels, books, kits in current:
            free = _crew(staff, returns)
            waits.extend((max(free, _labels(labels)), max(free, _holds(books)),
                          max(free, _rooms(kits))))
        scores = [(waits[line] + offset) // 10 for line, _, offset in tickets]
        winners = nlargest(k, ids, key=scores.__getitem__)
        replies.append(_display(winners, tickets, waits, scores))
    return tuple(replies)


def integrated(engine, payload):
    (k, desks, orders), frames = payload
    graph = engine.graph()
    handles = []
    targets = []
    for desk in desks:
        refs = tuple(graph.input(value) for value in desk)
        handles.append(refs)
        free = graph.call(_crew, refs[0], refs[1])
        for duration, queue in zip(_SERVICE, refs[2:]):
            available = graph.call(duration, queue)
            targets.append(graph.call(max, free, available))
    schedule = graph.compile(*targets)
    waits = schedule.apply({})

    tickets = _tickets(orders)
    by_line = [[] for _ in waits]
    scores = []
    for i, (line, _, offset) in enumerate(tickets):
        by_line[line].append((i, offset))
        scores.append((waits[line] + offset) // 10)
    ranking = engine.rank(tuple(scores), k)

    replies = []
    for edits in frames:
        updated = schedule.apply({handles[site][col]: x for site, col, x in edits})
        replacements = []
        for line, (old, new) in enumerate(zip(waits, updated)):
            if old == new:
                continue
            for i, offset in by_line[line]:
                points = (new + offset) // 10
                if scores[i] != points:
                    scores[i] = points
                    replacements.append((i, points))
        winners = ranking.apply(tuple(replacements))
        # A new finish minute can remain in the same ten-minute band.
        replies.append(_display(winners, tickets, updated, scores))
        waits = updated
    return tuple(replies)
