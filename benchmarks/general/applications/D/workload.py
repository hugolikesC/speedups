"""Summarize the status fields in successive transit departure exports."""

from random import Random


_CANCEL = b"\tC\n"
_PAGE = 4096


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    lines = []
    for route in range(1, 29):
        interval = (10, 12, 15, 20, 30)[pick(5)]
        for direction in b"AB":
            bay = 1 + pick(12)
            first = 300 + pick(interval)
            for minute in range(first, 1380, interval):
                r = pick(100)
                status = b"N" if r < 90 else b"L" if r < 97 else b"T" if r < 99 else b"C"
                lines.append(b"R%02d\t%c\t%02d%02d\t%d\t%c\n" %
                             (route, direction, minute // 60, minute % 60, bay, status))

    snapshots = [b"".join(lines)]
    for _ in range(4):
        # Each dispatch bulletin revises one or two departures.
        for _ in range(1 + pick(2)):
            i = pick(len(lines))
            line = lines[i]
            tag = b"LLLTC"[pick(5)] if line.endswith(b"\tN\n") else ord("N")
            lines[i] = line[:-2] + bytes((tag, 10))
        snapshots.append(b"".join(lines))
    snapshots.append(b"")  # End of service day.
    return {"Departure status totals and cancellation locations": tuple(snapshots)}


def _counts(data):
    return (data.count(b"\tN\n"), data.count(b"\tL\n"),
            data.count(b"\tT\n"), data.count(_CANCEL))


def _report(data, counts):
    first = last = -1
    if counts[3]:
        first = data.find(_CANCEL) + 1
        last = data.rfind(_CANCEL) + 1
    return len(data), data[:2], data[-2:], counts, first, last


def scan(data):
    """Count complete status markers anywhere, including in binary fragments."""
    return _report(data, _counts(data))


def merge(a, b):
    """Join summaries in byte order, including markers split at the cut."""
    n, head, tail, counts, first, last = a
    m, prefix, suffix, more, begin, end = b
    if not n:
        return b
    if not m:
        return a

    # Each side contributes at most two bytes. Every three-byte match here
    # straddles the cut, and at most one cancellation can straddle it.
    seam = tail + prefix
    extra = _counts(seam)
    combined = tuple(x + y + z for x, y, z in zip(counts, extra, more))
    if extra[3]:
        last = n - len(tail) + seam.index(_CANCEL) + 1
        if first < 0:
            first = last
    if begin >= 0:
        last = n + end
        if first < 0:
            first = n + begin
    return n + m, (head + prefix)[:2], (tail + suffix)[-2:], combined, first, last


class _Board:
    def __init__(self):
        self.pages = []

    def apply(self, data):
        n = len(data)
        if n <= _PAGE:
            self.pages = []
            return scan(data)

        # Count each marker on the page containing its newline. Two bytes
        # of preceding context are part of the cache key and of the count.
        old = self.pages
        pages = []
        normal = late = turned = cancelled = 0
        for i, base in enumerate(range(0, n, _PAGE)):
            start = base - 2 if base else 0
            stop = min(n, base + _PAGE)
            page = old[i] if i < len(old) else None
            if (page is None or len(page[0]) != stop - start
                    or not data.startswith(page[0], start)):
                section = data[start:stop]
                page = (section, _counts(section))
            pages.append(page)
            a, b, c, d = page[1]
            normal += a
            late += b
            turned += c
            cancelled += d
        self.pages = pages
        return _report(data, (normal, late, turned, cancelled))


def special():
    return _Board()
