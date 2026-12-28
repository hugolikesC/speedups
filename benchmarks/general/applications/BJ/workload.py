"""Reconstruct the edition manifest for a binder in a document archive."""

from random import Random


_LABEL = "Document archive binder edition changes"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Six frequently revised manuals share the binder with a longer catalog.
    editions = tuple(2 + pick(12) for _ in range(160 + pick(65)))
    popular = []
    while len(popular) < 6:
        slot = pick(len(editions))
        if slot not in popular:
            popular.append(slot)

    def assignment():
        slot = popular[pick(6)] if pick(3) else pick(len(editions))
        edition = 1 + pick(editions[slot]) if pick(4) else 0
        return slot, edition

    journal = bytearray()
    for _ in range(1650 + pick(550)):
        journal.extend(assignment())
    snapshots = [bytes(journal)]
    for _ in range(39):
        action = pick(16)
        if action == 0:
            # Undo a recent batch.
            del journal[-2 * (1 + pick(12)):]
        elif action == 1:
            # Correct the edition on a recent entry.
            pos = len(journal) - 2 * (1 + pick(24))
            journal[pos + 1] = pick(editions[journal[pos]] + 1)
        elif action > 2:
            for _ in range(1 + pick(20)):
                journal.extend(assignment())
        # An idle poll can repeat a snapshot. A transfer can end mid-record.
        if action > 2 and pick(8) == 0:
            snapshots.append(bytes(journal[:-1]))
        else:
            snapshots.append(bytes(journal))
    return {_LABEL: tuple(snapshots)}


def _pairs(data, offset):
    stream = iter(data)
    if offset:
        next(stream, None)
    # Each zip step consumes successive bytes from the same iterator.
    return zip(stream, stream)


def _freeze(entries):
    # Updating a dict value preserves the key's first insertion position.
    return bytes(entries), bytes(entries.values())


def _summary(data, even, odd):
    return (_freeze(even), _freeze(odd), len(data) & 1,
            data[0] if data else None, data[-1] if data else None)


def scan(data):
    """Summarize records beginning at both possible byte alignments."""
    return _summary(data, dict(_pairs(data, 0)), dict(_pairs(data, 1)))


def _join(left, right, bridge=None):
    entries = dict(zip(*left))
    if bridge is not None:
        slot, edition = bridge
        entries[slot] = edition
    entries.update(zip(*right))
    return _freeze(entries)


def merge(a, b):
    """Compose summaries of contiguous fragments, including a split record."""
    if a[3] is None:
        return b
    if b[3] is None:
        return a
    parity = a[2]
    aligned = _join(a[parity], b[0])
    crossing = _join(a[1 - parity], b[1], (a[4], b[3]))
    even, odd = (crossing, aligned) if parity else (aligned, crossing)
    return even, odd, parity ^ b[2], a[3], b[4]


class _Binder:
    __slots__ = ("previous", "views", "answer")

    def __init__(self):
        self.previous = None
        self.views = ({}, {})
        self.answer = None

    def apply(self, data):
        old = self.previous
        if old is None:
            start = 0
        elif data.startswith(old):
            if len(data) == len(old):
                return self.answer
            # The last byte can be the first half of a newly completed pair.
            start = max(0, len(old) - 1)
        else:
            self.views = ({}, {})
            start = 0

        chunk = data[start:] if start else data
        side = start & 1
        self.views[side].update(_pairs(chunk, 0))
        self.views[1 - side].update(_pairs(chunk, 1))
        self.previous = data
        self.answer = _summary(data, *self.views)
        return self.answer


def special():
    return _Binder()
