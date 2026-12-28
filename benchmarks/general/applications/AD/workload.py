"""Pixel totals and portrait counts from a packed photo dimension catalog."""

from random import Random
from struct import Struct


def _totals(data, record):
    if len(data) < 4:
        return (0,) * 8
    values = []
    for phase in range(4):
        pixels = portraits = 0
        stop = len(data) - (len(data) - phase) % 4
        for w, h in record.iter_unpack(data[phase:stop]):
            pixels += w * h
            if 0 < w < h:
                portraits += 1
        values.extend((pixels, portraits))
    return tuple(values)


def scan(data):
    return len(data), data[:3], data[-3:], _totals(data, Struct("<HH"))


def merge(a, b):
    n, head, tail, left = a
    m, front, back, right = b
    if not n:
        return b
    if not m:
        return a
    record = Struct("<HH")
    values = []
    for p in range(4):
        # Phase p in the concatenation corresponds to phase q in the right part.
        q = (p - n) % 4
        pixels = left[2*p] + right[2*q]
        portraits = left[2*p + 1] + right[2*q + 1]
        if q and n >= 4 - q and m >= q:
            w, h = record.unpack(tail[-(4 - q):] + front[:q])
            pixels += w * h
            portraits += 0 < w < h
        values.extend((pixels, portraits))
    return n + m, (head + front)[:3], (tail + back)[-3:], tuple(values)


class _Catalog:
    def __init__(self):
        self.record = Struct("<HH")
        self.nonzero = b"\x00" + b"\x01" * 255
        self.previous = b""
        self.reply = (0, b"", b"", (0,) * 8)

    def _update(self, data):
        old = self.previous
        common = min(len(data), len(old))
        extra = abs(len(data) - len(old))
        budget = len(data) // 16
        if common < 4 or extra > budget:
            return _totals(data, self.record)

        flags = b""
        if not extra or not (old.startswith(data) or data.startswith(old)):
            delta = (int.from_bytes(old[:common], "little")
                     ^ int.from_bytes(data[:common], "little"))
            changed = delta.to_bytes(common, "little").translate(self.nonzero)
            # An edit at i affects four-byte windows starting at i-3 through i.
            bits = int.from_bytes(changed, "little")
            bits |= bits >> 8
            bits |= bits >> 16
            flags = bits.to_bytes(common, "little")[:-3]
            if flags.count(1) + extra > budget:
                return _totals(data, self.record)

        totals = list(self.reply[3])
        unpack = self.record.unpack_from
        i = flags.find(1)
        while i >= 0:
            w, h = unpack(old, i)
            u, v = unpack(data, i)
            k = 2 * (i % 4)
            totals[k] += u * v - w * h
            totals[k + 1] += (0 < u < v) - (0 < w < h)
            i = flags.find(1, i + 1)

        if extra:
            longer, sign = (data, 1) if len(data) > len(old) else (old, -1)
            # Include windows straddling the shorter snapshot's end.
            for i in range(common - 3, len(longer) - 3):
                w, h = unpack(longer, i)
                k = 2 * (i % 4)
                totals[k] += sign * w * h
                if 0 < w < h:
                    totals[k + 1] += sign
        return tuple(totals)

    def apply(self, data):
        if data != self.previous:
            totals = self._update(data)
            self.reply = (len(data), data[:3], data[-3:], totals)
            self.previous = data
        return self.reply


def special():
    return _Catalog()


def cases(seed):
    random = Random(seed).random
    record = Struct("<HH")

    def draw(limit):
        return int(random() * limit)

    def size():
        shapes = ((4032, 3024), (6000, 4000), (3840, 2160),
                  (4608, 3456), (2048, 2048), (3000, 2000))
        w, h = shapes[draw(len(shapes))]
        return (w, h) if draw(5) < 3 else (h, w)

    photos = [size() if draw(30) else (0, 0) for _ in range(1536 + draw(512))]
    snapshots = []
    for revision in range(32):
        if revision in (10, 23):
            # A folder rescan replaces a contiguous part of the catalog.
            count = len(photos) // 3 + draw(len(photos) // 4)
            start = draw(len(photos) - count + 1)
            photos[start:start + count] = [size() for _ in range(count)]
        elif revision and revision % 7 == 0:
            photos.extend(size() for _ in range(1 + draw(8)))
        elif revision and revision % 11 == 0:
            del photos[-(1 + draw(4)):]
        elif revision:
            for _ in range(1 + draw(4)):
                i = draw(len(photos))
                w, h = photos[i]
                if not w:
                    photos[i] = size()
                elif w != h and draw(2):
                    photos[i] = h, w
                else:
                    photos[i] = max(1, w - 1 - draw(150)), max(1, h - 1 - draw(150))
        snapshots.append(b"".join(record.pack(w, h) for w, h in photos))
    return {"Photo library pixels and portrait count": tuple(snapshots)}
