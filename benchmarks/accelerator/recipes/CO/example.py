"""Select the four library pickup packets needing the most printer slots."""

from random import Random


_BRANCHES = 12
_WINDOWS = 6
_ROOMS = 2 * _BRANCHES
_PACKETS = _BRANCHES * _WINDOWS
_FIRST_ORDER = 2 * _ROOMS
_FIRST_TOTAL = _ROOMS + _PACKETS
_TAKE = 4


def label():
    return "Library hold shelf labels and room bookings"


def _order(draw):
    # Individual holds, group holds, replacement shelf tags, booked room.
    return draw(160), draw(55), draw(25), (None, 0, 1)[draw(3)]


def _session(draw, turnover):
    data = []
    for _ in range(_ROOMS):
        data.extend((12 + draw(41), draw(5)))
    for _ in range(_PACKETS):
        data.extend(_order(draw))
    initial = tuple(data)
    frames = []
    for step in range(24):
        # The same day is reviewed four times per pickup window. Finished
        # windows fall off the list. A new day starts with all windows open.
        first_window = 0 if turnover else step // 4
        edits = []
        if step and turnover:
            # New service day. The physical room sizes stay the same.
            for room in range(_ROOMS):
                edits.append((2 * room + 1, draw(8)))
            for packet in range(_PACKETS):
                edits.extend(enumerate(_order(draw), _FIRST_ORDER + 4 * packet))
        elif step:
            # The desk revises an order or moves its group to a different room.
            window = first_window + draw(_WINDOWS - first_window)
            packet = draw(_BRANCHES) * _WINDOWS + window
            i = _FIRST_ORDER + 4 * packet
            edits.append((i, max(0, data[i] + draw(23) - 11)))
            edits.append((i + 3, (None, 0, 1)[draw(3)]))
            if step % 3 == 0:
                edits.append((2 * draw(_ROOMS) + 1, draw(8)))
            if step % 4 == 0:
                edits.append((i + 2, draw(25)))
        for index, value in edits:
            data[index] = value

        first = draw(_BRANCHES) if turnover else 0
        count = 8 + draw(5) if turnover else _BRANCHES
        route = tuple((first + j) % _BRANCHES for j in range(count))
        requests = tuple(branch * _WINDOWS + window
                         for window in range(first_window, _WINDOWS) for branch in route)
        frames.append((tuple(edits), requests))
    return initial, tuple(frames)


def inputs(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"local": _session(draw, False), "turnover": _session(draw, True)}


def _compute(question, read, ask):
    if question < _ROOMS:
        # Seated handovers require one usable place per copy.
        return read(2 * question) - read(2 * question + 1)
    if question < _FIRST_TOTAL:
        packet = question - _ROOMS
        start = _FIRST_ORDER + 4 * packet
        group = read(start + 1)
        if not group:
            return 0
        room = read(start + 3)
        if room is None:
            return group
        seats = ask(2 * (packet // _WINDOWS) + room)
        return max(0, group - seats)
    packet = question - _FIRST_TOTAL
    start = _FIRST_ORDER + 4 * packet
    return read(start) + read(start + 2) + ask(_ROOMS + packet)


def _sheets(labels):
    return (labels + 11) // 12


def _slots(sheets):
    if not sheets:
        return 0
    # Planning allowances in seconds, rounded up to half-minute slots.
    seconds = 20 + 8 * sheets + 15 * ((sheets - 1) // 10)
    return (seconds + 29) // 30


def _tickets(requests, labels, winners):
    return tuple((requests[i], labels[i]) for i in winners)


def direct(payload):
    initial, frames = payload
    data = list(initial)
    out = []
    for edits, requests in frames:
        for index, value in edits:
            data[index] = value
        labels = []
        priorities = []
        for packet in requests:
            i = _FIRST_ORDER + 4 * packet
            extra = data[i + 1]
            room = data[i + 3]
            if extra and room is not None:
                r = 2 * (2 * (packet // _WINDOWS) + room)
                extra = max(0, extra - data[r] + data[r + 1])
            total = data[i] + data[i + 2] + extra
            labels.append(total)
            priorities.append(_slots(_sheets(total)))
        winners = sorted(range(len(requests)), key=priorities.__getitem__, reverse=True)
        out.append(_tickets(requests, labels, winners[:_TAKE]))
    return tuple(out)


def integrated(engine, payload):
    initial, frames = payload
    questions = engine.queries(initial, _FIRST_TOTAL + _PACKETS, _compute)
    longest = engine.map(_sheets).then(_slots).top(_TAKE)
    out = []
    previous = None
    for edits, requests in frames:
        if requests != previous:
            targets = tuple(_FIRST_TOTAL + packet for packet in requests)
            previous = requests
        labels = questions.apply(dict(edits), targets)
        winners = longest.apply(labels)
        out.append(_tickets(requests, labels, winners))
    return tuple(out)
