"""Recover a transit ticket dispenser's selected route and blank stock."""

from random import Random


_ROUTES = 4
_CAPACITY = 50
_PRINT = 0
_REFILL = 1
_HANDOVER = 2
_SELECT = 3  # Four route buttons, numbered 3 through 6.


def _transitions():
    full = _CAPACITY * _ROUTES
    states = range(full + _ROUTES)
    issue = bytes(s - _ROUTES if s >= _ROUTES else s for s in states)
    refill = bytes(full + s % _ROUTES for s in states)
    handover = bytes([full]) * len(states)
    buttons = tuple(bytes(s - s % _ROUTES + r for s in states)
                    for r in range(_ROUTES))
    return (issue, refill, handover, *buttons)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(120):
        stock = pick(_CAPACITY + 1)
        initial = stock * _ROUTES + pick(_ROUTES)
        log = bytearray()
        for _ in range(280 + pick(121)):
            action = pick(1000)
            if action == 0:
                log.append(_HANDOVER)
                stock = _CAPACITY
            elif stock == 0 or (stock < 4 and action < 50):
                log.append(_REFILL)
                stock = _CAPACITY
            elif action < 210:
                log.append(_SELECT + pick(_ROUTES))
            else:
                log.append(_PRINT)
                stock -= 1
        histories.append((initial, bytes(log)))
    return {"Transit ticket stock and selected route": (_transitions(), tuple(histories))}


def special(label, table, histories):
    """Resolve the two independent fields from the raw log on each call."""
    answers = []
    paper_only = bytes((_PRINT, _REFILL))
    for initial, events in histories:
        # The final button or handover fixes the route regardless of prior stock.
        prefix = events.rstrip(paper_only)
        state = table[prefix[-1]][initial] if prefix else initial
        route = state % _ROUTES

        # A fresh cassette supersedes all earlier consumption.
        start = events.rfind(_REFILL) + 1
        handover = events.rfind(_HANDOVER, start)
        if handover >= 0:
            start = handover + 1
        stock = _CAPACITY if start else initial // _ROUTES
        remaining = stock - events.count(_PRINT, start)
        answers.append(max(0, remaining) * _ROUTES + route)
    return tuple(answers)
