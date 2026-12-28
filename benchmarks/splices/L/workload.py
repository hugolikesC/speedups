"""Checksums for raw line-scan images while dropped and repeated rows are repaired."""

from random import Random
from zlib import adler32


_MOD = 65521
_MASK = 65535
_WIDTH = 512


def scan(data):
    return len(data), adler32(data)


def merge(left, right):
    n, first = left
    m, second = right
    offset = (first & _MASK) - 1
    low = (offset + (second & _MASK)) % _MOD
    high = ((first >> 16) + (second >> 16) + m * offset) % _MOD
    return n + m, (high << 16) | low


def _acquisition(pick):
    # A gray wedge chart, with small exposure changes and horizontal jitter.
    image = bytearray()
    for band in range(24):
        line = b"".join(bytes([8 * i + pick(1, 6)]) * 16 for i in range(32))
        if band % 2:
            line = line[::-1]
        for _ in range(16):
            shift = pick(0, 3)
            image.extend(line[shift:] + line[-1:] * shift)

    repairs = []

    def damage(at, length, payload):
        original = bytes(image[at:at + length])
        repairs.append((at, at + len(payload), original))
        image[at:at + length] = payload

    # Work backwards so damage at later lines never moves an earlier offset.
    for base in (256, 128, 0):
        for row in (pick(120, 127), pick(109, 116)):
            x, width = pick(0, 448), pick(3, 32)
            damage((base + row) * _WIDTH + x, width, bytes(width))

        bad_rows = pick(2, 6) if pick(0, 1) else pick(14, 18)
        damage((base + pick(89, 96)) * _WIDTH, 10 * _WIDTH, b"\xff" * (bad_rows * _WIDTH))
        at = (base + pick(60, 66)) * _WIDTH
        damage(at, 0, bytes(image[at:at + pick(8, 20) * _WIDTH]))
        damage((base + pick(4, 18)) * _WIDTH, pick(16, 40) * _WIDTH, b"")

    repairs.reverse()
    return bytes(image), repairs


def cases(seed: int) -> dict[str, tuple]:
    draw = Random(seed).random

    def pick(lo, hi):
        return lo + int(draw() * (hi - lo + 1))

    initial, edits = _acquisition(pick)
    for _ in range(4):
        revision, repairs = _acquisition(pick)
        edits.append((0, 384 * _WIDTH, revision))
        edits.extend(repairs)
    return {"strip-scan-repair": (initial, scan, merge, edits)}


def _part(buf, start, stop, seed=0):
    if start == stop:
        return seed
    # Release both views before resizing the bytearray, even with delayed GC.
    with memoryview(buf) as view, view[start:stop] as section:
        return adler32(section, seed)


def _measure(buf, start, stop, pos, a):
    """Return the removed interval's zero-seed Adler and prefix A at start."""
    if pos < start:
        a += _part(buf, pos, start) & _MASK
        pos = start
    elif pos > stop:
        a -= _part(buf, stop, pos) & _MASK
        pos = stop

    # A landmark inside the cut splits its scan, with no double counting.
    before = _part(buf, start, pos)
    cut = _part(buf, pos, stop, before)
    return cut, a - (before & _MASK)


class _Checksum:
    def __init__(self, initial):
        self.buf = bytearray(initial)
        self.result = scan(initial)
        self.pos, self.a = 0, 1

    def value(self):
        return self.result

    def replace(self, start, stop, data):
        n, checksum = self.result
        removed, added = stop - start, len(data)
        if not removed and not added:
            return self.result
        tail = n - stop
        delta = added - removed
        shift = delta % _MOD
        gap = 0
        if shift:
            # The start, last edit boundary and end all have known prefix sums.
            pos, a = self.pos, self.a
            gap = max(start - pos, pos - stop, 0)
            if start < gap:
                pos, a, gap = 0, 1, start
            if tail < gap:
                pos, a, gap = n, checksum & _MASK, tail

        if removed + gap >= start + tail:
            # Cheaper to scan the survivors than recover the removed interval.
            if start or tail:
                self.buf[start:stop] = data
            else:
                self.buf = bytearray(data)
            self.result = len(self.buf), adler32(self.buf)
            self.pos, self.a = 0, 1
            return self.result

        inserted = adler32(data, 0) if added else 0
        if shift:
            cut, prefix = _measure(self.buf, start, stop, pos, a)
            self.pos = start + added
            self.a = (prefix + (inserted & _MASK)) % _MOD
        else:
            cut = _part(self.buf, start, stop)
            prefix = 0

        diff = (inserted & _MASK) - (cut & _MASK)
        if not shift:
            if stop <= self.pos:
                self.pos += delta
                self.a = (self.a + diff) % _MOD
            elif start < self.pos:
                self.pos, self.a = 0, 1

        low = ((checksum & _MASK) + diff) % _MOD
        high = ((checksum >> 16) + (inserted >> 16) - (cut >> 16)
                + shift * prefix + tail * diff) % _MOD
        self.buf[start:stop] = data
        self.result = n + delta, (high << 16) | low
        return self.result


def special(initial, scan, merge):
    return _Checksum(initial)
