"""Summarize release decisions in successive factory work order exports."""

from random import Random


def _counts(data):
    return (data.count(b"\tP\n"), data.count(b"\tR\n"),
            data.count(b"\tH\n"), data.count(b"\tD\n"))


def _reply(data, counts):
    return (len(data), data[:2], data[-2:], counts,
            data.find(b"\tH\n"), data.rfind(b"\tH\n"))


def scan(data):
    return _reply(data, _counts(data))


def merge(a, b):
    left, head, tail, totals, first, last = a
    right, next_head, next_tail, added, first_b, last_b = b
    # A three-byte marker inside this bridge must cross the join.
    bridge = tail + next_head
    crossing = _counts(bridge)
    counts = tuple(x + y + z for x, y, z in zip(totals, added, crossing))
    if crossing[2]:
        last = left - len(tail) + bridge.find(b"\tH\n")
        if first < 0:
            first = last
    if first_b >= 0:
        if first < 0:
            first = left + first_b
        last = left + last_b
    return (left + right, (head + next_head)[:2], (tail + next_tail)[-2:],
            counts, first, last)


class _Board:
    __slots__ = ("size", "pages")

    def __init__(self):
        self.size = -1
        self.pages = []

    def apply(self, data):
        if self.size != len(data):
            self.size = len(data)
            self.pages = [None] * ((self.size + 4095) // 4096)
        planned = released = held = deferred = 0
        for i, saved in enumerate(self.pages):
            # A page owns markers ending in it, including those that
            # start in the preceding two bytes.
            start = max(0, i * 4096 - 2)
            if saved is None or not data.startswith(saved[0], start):
                block = data[start:(i + 1) * 4096]
                saved = block, _counts(block)
                self.pages[i] = saved
            p, r, h, d = saved[1]
            planned += p
            released += r
            held += h
            deferred += d
        return _reply(data, (planned, released, held, deferred))


def special():
    return _Board()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    rows = []
    days = []
    serial = 30000 + pick(9000)
    for day in range(1, 6):
        start = len(rows)
        count = 232 + pick(57)
        for slot in range(count):
            minute = 360 + 900 * slot // count
            machine = 1 + pick(16)
            part = 1000 + pick(9000)
            units = 1 + pick(500)
            status = b"PPPRRRRRRH"[pick(10)]
            rows.append(b"%d\t%d\t%d\t%d\t%d\t%d\t%c\n" %
                        (serial, day, minute, machine, part, units, status))
            serial += 1
        days.append((start, len(rows)))

    def revise(start, count, choices):
        for i in range(start, start + count):
            code = choices[pick(len(choices))]
            rows[i] = rows[i][:-2] + bytes((code, 10))

    snapshots = [b"".join(rows)]
    for start, stop in days:
        # First releases and a follow-up review during the opening hour.
        revise(start, 8 + pick(8), b"RRRRH")
        snapshots.append(b"".join(rows))
        revise(start + pick(12), 2 + pick(4), b"RRH")
        snapshots.append(b"".join(rows))
        # A midday refresh occasionally includes a material hold.
        if pick(3) == 0:
            revise(start + pick(stop - start), 1, b"H")
        snapshots.append(b"".join(rows))
        # Decide which late jobs to release, hold or defer.
        count = 8 + pick(8)
        revise(stop - count, count, b"RRHDD")
        snapshots.append(b"".join(rows))
        count = 2 + pick(4)
        revise(stop - count, count, b"RDD")
        snapshots.append(b"".join(rows))
    return {"Factory work order release board": tuple(snapshots)}
