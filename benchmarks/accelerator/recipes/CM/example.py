"""Preview paper usage for a city library's shared print queue."""

from random import Random


_COLUMNS = 6
_ROWS = 8


def label():
    return "Library shelf labels hold slips and room booking cards"


def _tickets(draw, size):
    data = bytearray()
    while len(data) < size:
        width = (1, 2, 2, 3)[draw(4)]
        copies = 1 + draw((20, 6, 3)[width - 1])
        data.extend(bytes((width,)) * copies)
    return bytes(data[:size])


def _packet(draw):
    # A packet sent to another branch needs a separate strip of paper.
    branch = draw(3) == 0
    kind = draw(5)
    if kind == 0:
        counts = (1 + draw(4), 0, 0)
    elif kind == 1:
        counts = (0, 1 + draw(6), 0)
    elif kind == 2:
        counts = (0, 0, 1 + draw(3))
    else:
        counts = (8 + draw(80), draw(20), draw(8))
    return branch, counts


def _offers(draw):
    return [_packet(draw) for _ in range(36 + draw(29))]


def _stream(draw, turnover):
    size = 4096 + draw(513)
    offers = _offers(draw)
    frames = [(None, _tickets(draw, size), tuple(offers))]
    cursor = draw(size)
    for _ in range(17):
        if turnover:
            # Replace a large block of orders after a branch resubmission.
            remove = 1800 + draw(801)
            insert = remove + draw(49) - 24
            start = draw(size - remove + 1)
            offers = _offers(draw)
        else:
            # Desk corrections stay near the last edit or append new work.
            remove = draw(13)
            insert = draw(13) if remove else 1 + draw(12)
            if draw(5) == 0:
                cursor = size
            elif draw(4) == 0:
                cursor = draw(size)
            start = min(size - remove, max(0, cursor + draw(41) - 20))
            if draw(3) == 0:
                offers[draw(len(offers))] = _packet(draw)
        frames.append(((start, start + remove), _tickets(draw, insert), tuple(offers)))
        size += insert - remove
        cursor = start + insert
    return tuple(frames)


def inputs(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"local": _stream(draw, False), "turnover": _stream(draw, True)}


def _pack(free, counts):
    """Place three runs in order, skipping whole rows of identical pieces."""
    added = 0
    for width, count in enumerate(counts, 1):
        if width * count <= free:
            free -= width * count
        else:
            left = count - free // width
            full, last = divmod(left - 1, _COLUMNS // width)
            added += full + 1
            free = _COLUMNS - (last + 1) * width
    return added, free


def direct(payload):
    queue = bytearray()
    replies = []
    for span, data, offers in payload:
        if span is None:
            queue[:] = data
        else:
            start, end = span
            queue[start:end] = data
        free = rows = 0
        for width in queue:
            if width > free:
                rows += 1
                free = _COLUMNS
            free -= width
        unused = -rows % _ROWS
        estimates = []
        for separate, counts in offers:
            added, tail = _pack(0 if separate else free, counts)
            sheets = (added + _ROWS - 1 - unused) // _ROWS
            estimates.append((added, sheets, tail))
        replies.append(((rows + unused) // _ROWS, unused, free, tuple(estimates)))
    return tuple(replies)


def _preview(offer, read):
    separate, counts = offer
    added, tail = _pack(0 if separate else read("free"), counts)
    # If the packet fits in the current row, sheet space is irrelevant.
    sheets = (added + _ROWS - 1 - read("unused")) // _ROWS if added else 0
    return added, sheets, tail


def integrated(engine, payload):
    table, weights = [], []
    for free in range(_COLUMNS):
        exits = bytearray([free]) * 256
        starts = [0] * 256
        for width in (1, 2, 3):
            if width > free:
                starts[width] = 1
                exits[width] = _COLUMNS - width
            else:
                exits[width] = free - width
        table.append(bytes(exits))
        weights.append(tuple(starts))

    layout = engine.scan(tuple(table), tuple(weights), start=0)
    preview = engine.watch(_preview, {"unused": 0, "free": 0})
    replies = []
    for span, data, offers in payload:
        if span is None:
            free, rows = layout.apply(data)
        else:
            free, rows = layout.edit(span[0], span[1], data)
        unused = -rows % _ROWS
        estimates = preview.apply(offers, {"unused": unused, "free": free})
        replies.append(((rows + unused) // _ROWS, unused, free, estimates))
    return tuple(replies)
