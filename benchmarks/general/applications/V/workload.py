"""Weekly campervan availability for three-day and seven-day reservations."""

from random import Random


_NAME = "Three and seven day campervan reservations"
# Only the ASCII full stop (46) represents an open day.
_AVAILABILITY = b"\x00" * 46 + b"\x01" + b"\x00" * 209


def _calendar(draw):
    # Existing reservations and workshop visits over fourteen weeks.
    days = bytearray()
    while len(days) < 98:
        days.extend(b"." * int(13 * draw()))
        if draw() < 0.1:
            days.extend(b"M" * (1 + int(3 * draw())))
        else:
            days.extend(b"B" * (2 + int(8 * draw())))
    return days[:98]


def cases(seed):
    draw = Random(seed).random
    fleet = [_calendar(draw) for _ in range(256)]
    snapshots = []
    for week in range(5):
        begin = week * 7
        export = bytearray()
        for van, days in enumerate(fleet, 1000):
            # A hold lasts until the next review, then converts or expires.
            if b"H" in days:
                days[:] = days.replace(b"H", b"B" if draw() < 0.7 else b".")
            for status in (b"B", b"H"):
                duration = 2 + int(8 * draw())
                start = begin + int((71 - duration) * draw())
                end = start + duration
                if days.count(b".", start, end) == duration:
                    days[start:end] = status * duration
            export.extend(b"%04d|" % van)
            export.extend(days[begin:begin + 70])
            export.append(10)
        snapshots.append(bytes(export))
    return {_NAME: tuple(snapshots)}


def _measure(flags):
    # Bit 8*i represents day i. Intersect shifted copies to mark valid starts.
    days = int.from_bytes(flags, "little")
    three = days & (days >> 8) & (days >> 16)
    seven = three & (days >> 24) & (three >> 32)
    edge = min(6, len(flags))
    prefix = edge - len(flags[:6].lstrip(b"\x01"))
    suffix = edge - len(flags[-6:].rstrip(b"\x01"))
    return (len(flags), prefix, suffix, days.bit_count(),
            (three.bit_count(), flags.find(b"\x01" * 3)),
            (seven.bit_count(), flags.find(b"\x01" * 7)))


def scan(data):
    return _measure(data.translate(_AVAILABILITY))


def _windows(size, offset, suffix, prefix, left, right):
    # A crossing window takes at least one byte from each side.
    take = min(size - 1, suffix)
    cross = max(0, take + min(size - 1, prefix) - size + 1)
    first = left[1]
    if first < 0:
        if cross:
            first = offset - take
        elif right[1] >= 0:
            first = offset + right[1]
    return left[0] + cross + right[0], first


def merge(a, b):
    n, head, tail, free, short, long = a
    m, start, end, open_days, trip, week = b
    return (n + m,
            min(6, head + start) if head == n else head,
            min(6, tail + end) if end == m else end,
            free + open_days,
            _windows(3, n, tail, start, short, trip),
            _windows(7, n, tail, start, long, week))


class _Desk:
    __slots__ = ("flags", "answer")

    def __init__(self):
        self.flags = None
        self.answer = None

    def apply(self, data):
        flags = data.translate(_AVAILABILITY)
        if flags != self.flags:
            self.answer = _measure(flags)
            self.flags = flags
        return self.answer


def special():
    return _Desk()
