"""Track a parcel that stays in one pocket of a bidirectional carousel."""

from random import Random


_POCKETS = 96
_LABEL = "Parcel positions on a bidirectional sorting carousel"


def cases(seed):
    draw = Random(seed).random
    n = _POCKETS
    table = (bytes((i + 1) % n for i in range(n)),
             bytes((i - 1) % n for i in range(n)))
    histories = []
    for _ in range(64):
        initial = int(draw() * n)
        limit = 512 + int(draw() * 1024)
        events = bytearray()
        while len(events) < limit:
            # A new scan request brings another pocket to the reader.
            distance = 1 + int(draw() * (n - 1))
            if distance <= n // 2:
                events.extend(b"\x00" * distance)
            else:
                events.extend(b"\x01" * (n - distance))
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    size = len(table[0])
    return tuple((initial + len(events) - 2 * events.count(1)) % size
                 for initial, events in histories)
