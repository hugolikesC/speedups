"""Summarize successive daily departure sheets by trip status."""

from random import Random


LABEL = "Transit service revisions at opening and closing"
CODES = (b"RUN", b"SHT", b"DPT", b"CXL")
ENDINGS = (b"\tRUN\n", b"\tSHT\n", b"\tDPT\n", b"\tCXL\n")


def scan(data):
    """Return closed line count, status totals and the two boundary fragments."""
    return (data.count(10), tuple(data.count(tag) for tag in ENDINGS),
            data[:4], data[-4:])


def merge(a, b):
    seam = a[3] + b[2]
    counts = tuple(x + y + seam.count(tag)
                   for x, y, tag in zip(a[1], b[1], ENDINGS))
    return a[0] + b[0], counts, (a[2] + b[2])[:4], (a[3] + b[3])[-4:]


class _Sheet:
    """Keep a verified copy of the part between the morning and evening edits."""

    __slots__ = ("body", "offset", "summary")

    def __init__(self):
        self.body = b""
        self.offset = 0
        self.summary = None

    def apply(self, data):
        if len(data) < 1024:
            return scan(data)

        body, left = self.body, self.offset
        if not body or not data.startswith(body, left):
            # An inserted early run may have shifted the entire daytime service.
            left = data.find(b"\n07:") + 1
            if not left:
                return scan(data)
            if not body or not data.startswith(body, left):
                right = data.rfind(b"\n20:") + 1
                if right - left < 1024:
                    return scan(data)
                body = self.body = data[left:right]
                self.summary = scan(body)
            self.offset = left

        right = left + len(body)
        lines, counts, _, _ = self.summary
        lines += data.count(10, 0, left) + data.count(10, right)
        # Count every five-byte marker starting before or ending after the body.
        totals = tuple(n + data.count(tag, 0, left + 4) + data.count(tag, right - 4)
                       for n, tag in zip(counts, ENDINGS))
        return lines, totals, data[:4], data[-4:]


def special():
    return _Sheet()


def _export(trips):
    return b"".join(b"%02d:%02d\tR%02d\t%s\t%05d\t%s\n" %
                    (t // 60, t % 60, route, direction, serial, status)
                    for t, route, direction, serial, status in sorted(trips))


def _edit(trips, start, stop, serial, pick):
    choices = [i for i, row in enumerate(trips) if start <= row[0] < stop]
    i = choices[pick(len(choices))]
    t, route, direction, number, status = trips[i]
    action = pick(10)
    if action == 0 and len(choices) > 8:
        trips.pop(i)
    elif action <= 2:
        trips.append((start + pick(stop - start), route, direction, serial, b"RUN"))
        serial += 1
    elif action < 6:
        delta = (1 + pick(8)) * (1 if pick(2) else -1)
        t = min(stop - 1, max(start, t + delta))
        trips[i] = t, route, direction, number, status
    else:
        status = CODES[1 + pick(3)] if status == b"RUN" else b"RUN"
        trips[i] = t, route, direction, number, status
    return serial


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    trips = []
    for route in range(1, 9):
        for direction in (b"I", b"O"):
            minute = 270 + pick(40)
            while minute < 1440:
                kind = b"RUN" if pick(20) else CODES[1 + pick(3)]
                trips.append((minute, route, direction, len(trips), kind))
                if 420 <= minute < 600 or 960 <= minute < 1140:
                    minute += 8 + pick(7)
                elif 420 <= minute < 1260:
                    minute += 14 + pick(10)
                else:
                    minute += 22 + pick(18)

    serial = len(trips)
    snapshots = [b"", _export(trips)]
    for _ in range(28):
        for start, stop in ((270, 420), (1260, 1440)):
            for _ in range(1 + pick(3)):
                serial = _edit(trips, start, stop, serial, pick)
        if pick(6) == 0:
            serial = _edit(trips, 420, 1260, serial, pick)
        snapshots.append(_export(trips))
    return {LABEL: tuple(snapshots)}
