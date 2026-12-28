"""Find seven-day rental openings in complete fleet calendar snapshots."""

from random import Random


_NAME = "Weekly rental openings across a campervan fleet"
# ASCII period is byte 46. Keep its low bit and clear every other byte.
_FREE = b"\x00" * 46 + b"\x01" + b"\x00" * 209


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    days = 84
    calendars = [bytearray(b"." * days) for _ in range(100 + pick(40))]
    stays = []
    for row in calendars:
        start = pick(12)
        while start < days:
            end = min(days, start + 2 + pick(10))
            mark = b"BBBH.."[pick(6)]
            row[start:end] = bytes((mark,)) * (end - start)
            stays.append((row, start, end))
            start = end + 1 + pick(12)

    snapshots = []
    for poll in range(48):
        if poll and pick(6) == 0:
            row, start, end = stays[pick(len(stays))]
            status = row[start]
            if status == ord("."):
                update = b"H"
            elif status == ord("H") and pick(2):
                update = b"B"
            else:
                update = b"."
            row[start:end] = update * (end - start)
        snapshots.append(b"\n".join(calendars))
    return {_NAME: tuple(snapshots)}


def scan(data):
    """Return length, capped free prefix and suffix, start count, first offset."""
    n = len(data)
    left, right = data[:6], data[-6:]
    prefix = len(left) - len(left.lstrip(b"."))
    suffix = len(right) - len(right.rstrip(b"."))
    first = data.find(b".......")
    if first < 0:
        return n, prefix, suffix, 0, -1

    # One bit per byte position. Two overlapping runs of four cover seven days.
    starts = int.from_bytes(data.translate(_FREE), "little")
    starts &= starts >> 8
    starts &= starts >> 16
    starts &= starts >> 24
    return n, prefix, suffix, starts.bit_count(), first


def merge(a, b):
    n, head, tail, count, first = a
    m, prefix, suffix, more, later = b
    crossing = max(0, tail + prefix - 6)
    if first < 0:
        if crossing:
            first = n - tail
        elif later >= 0:
            first = n + later
    if head == n:
        head = min(6, n + prefix)
    if suffix == m:
        suffix = min(6, m + tail)
    return n + m, head, suffix, count + crossing + more, first


class _Poller:
    __slots__ = ("previous", "reply")

    def __init__(self):
        self.previous = None
        self.reply = None

    def apply(self, data):
        if data != self.previous:
            self.reply = scan(data)
            self.previous = data
        return self.reply


def special():
    return _Poller()
