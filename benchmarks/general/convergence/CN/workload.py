"""Recover the service settings of onboard ticket machines on a ring line."""

from random import Random


_LABEL = "Ring line ticket machine settings"
_STOPS = 24
_STATES = 3 * 2 * _STOPS
_NEXT = 0
_SKIP = 1
_TURN = 2
_CLOCKWISE = 3
_COUNTERCLOCKWISE = 4
_STANDARD = 5
_PEAK = 6
_PROMOTION = 7


def _advance(event, state):
    profile, position = divmod(state, 2 * _STOPS)
    reverse, stop = divmod(position, _STOPS)
    if event == _NEXT or event == _SKIP:
        distance = 1 if event == _NEXT else 2
        stop = (stop - distance if reverse else stop + distance) % _STOPS
    elif event == _TURN:
        reverse = 1 - reverse
    elif event == _CLOCKWISE or event == _COUNTERCLOCKWISE:
        stop = 0
        reverse = event - _CLOCKWISE
    else:
        profile = event - _STANDARD
    return (2 * profile + reverse) * _STOPS + stop


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_advance(event, state) for state in range(_STATES))
                  for event in range(8))
    histories = []
    for vehicle in range(44):
        # Some vehicles have a recent checkpoint, others span several shifts.
        arrivals = 1100 + pick(901) if vehicle < 32 else 60 + pick(181)
        initial = pick(_STATES)
        profile = initial // (2 * _STOPS)
        service_left = 1 + pick(320)
        tariff_left = 1 + pick(160)
        limited = pick(4) == 0
        events = bytearray()
        for _ in range(arrivals):
            if service_left == 0:
                events.append(_CLOCKWISE + pick(2))
                service_left = 160 + pick(241)
                limited = pick(4) == 0
            elif pick(400) == 0:
                events.append(_TURN)
            if tariff_left == 0:
                if profile == 0:
                    profile = 2 if pick(10) == 0 else 1
                else:
                    profile = 0
                events.append(_STANDARD + profile)
                tariff_left = 80 + pick(161)
            events.append(_SKIP if pick(100) < (45 if limited else 4) else _NEXT)
            service_left -= 1
            tariff_left -= 1
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Recover route and ticket settings independently from the supplied logs."""
    answers = []
    for state, events in histories:
        depot = max(events.rfind(_CLOCKWISE), events.rfind(_COUNTERCLOCKWISE))
        tariff = max(events.rfind(_STANDARD), events.rfind(_PEAK),
                     events.rfind(_PROMOTION))
        # Dispatch sets only the route. The last tariff may predate it.
        if depot >= 0:
            state = table[events[depot]][state]
        if tariff >= 0:
            state = table[events[tariff]][state]

        mode, stop = divmod(state, _STOPS)
        direction = -1 if mode & 1 else 1
        start = depot + 1
        while True:
            turn = events.find(_TURN, start)
            end = len(events) if turn < 0 else turn
            steps = events.count(_NEXT, start, end) + 2 * events.count(_SKIP, start, end)
            stop += direction * steps
            if turn < 0:
                break
            direction = -direction
            start = turn + 1
        mode = (mode & ~1) + (direction < 0)
        answers.append(mode * _STOPS + stop % _STOPS)
    return tuple(answers)
