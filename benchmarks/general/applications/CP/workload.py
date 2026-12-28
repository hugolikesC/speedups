"""Check line-breaking characters and replacement glyphs in a catalog proof."""

from random import Random


# UTF-8 for nonbreaking space, soft hyphen, narrow nonbreaking space,
# zero-width space, word joiner and the replacement character.
_MARKS = (b"\xc2\xa0", b"\xc2\xad", b"\xe2\x80\xaf",
          b"\xe2\x80\x8b", b"\xe2\x81\xa0", b"\xef\xbf\xbd")


def scan(data):
    counts = tuple(data.count(mark) for mark in _MARKS)
    return len(data), counts, data[:2], data[-2:]


def merge(a, b):
    n, left, head, tail = a
    m, right, first, last = b
    short = tail[-1:] + first[:1]
    long = tail + first
    counts = tuple(x + y + (short if len(mark) == 2 else long).count(mark)
                   for mark, x, y in zip(_MARKS, left, right))
    return n + m, counts, (head + first)[:2], (tail + last)[-2:]


def _revise(old, data, counts):
    m, n = len(old), len(data)
    common = min(m, n)
    if common < 1024 or m >= 2 * n:
        return scan(data)

    # Match disjoint chunks from both ends, allowing the lengths to differ.
    front = back = 0
    size = 1 << (common.bit_length() - 1)
    while size >= 256:
        if front + back + size <= common:
            if old.startswith(data[front:front + size], front):
                front += size
        if front + back + size <= common:
            if old.startswith(data[n - back - size:n - back], m - back - size):
                back += size
        size >>= 1

    # Include two bytes on both sides to catch marks straddling an edit.
    lo = max(0, front - 2)
    skip = max(0, back - 2)
    if 2 * (lo + skip) <= m:
        return scan(data)
    updated = tuple(c - old.count(mark, lo, m - skip) + data.count(mark, lo, n - skip)
                    for mark, c in zip(_MARKS, counts))
    return n, updated, data[:2], data[-2:]


class _Proof:
    __slots__ = ("previous", "answer")

    def __init__(self):
        self.previous = b""
        self.answer = scan(b"")

    def apply(self, data):
        if data != self.previous:
            self.answer = _revise(self.previous, data, self.answer[1])
            self.previous = data
        return self.answer


def special():
    return _Proof()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def entry(number):
        product = ("desk", "cabinet", "shelf", "bench", "table")[pick(5)]
        finish = ("linen", "walnut", "oak", "slate", "maple")[pick(5)]
        feature = ("Adjust\u00adable feet", "Remov\u00adable panels",
                   "Preassembled frame", "Replace\u00adable trim")[pick(4)]
        gap = (" ", "\u00a0", "\u202f")[pick(3)]
        joiner = "\u2060" if pick(3) == 0 else ""
        split = "\u200b" if pick(2) else ""
        if pick(35) == 0:
            finish = finish[:-1] + "\ufffd"
        text = (f"Plate\u00a0{number:03d}  {product} in {finish} finish\n"
                f"Width {500 + 25 * pick(48)}{gap}mm, depth {300 + 20 * pick(24)}{gap}mm. "
                f"{feature}. Order code {number:03d}{joiner}-{pick(90) + 10}/{split}B.\n\n")
        return text.encode("utf-8")

    # Import a draft, then revise individual listings.
    records = [entry(i) for i in range(1, 181 + pick(20))]
    proofs = [b"", b"".join(records)]
    for _ in range(9):
        i = pick(len(records))
        records[i] = entry(i + 1)
        proofs.append(b"".join(records))

    # Apply house style across the catalog before importing a new section.
    for source, target in ((b"\xc2\xa0mm", b"\xe2\x80\xafmm"),
                           (b"\xc2\xad", b""), (b"\xe2\x80\x8b", b"")):
        records = [r.replace(source, target) for r in records]
        proofs.append(b"".join(records))

    start = 50 + pick(80)
    records[start:start] = [entry(500 + j) for j in range(24)]
    proofs.append(b"".join(records))
    for _ in range(7):
        j = pick(24)
        records[start + j] = entry(500 + j)
        proofs.append(b"".join(records))

    # Move the inserted section, drop discontinued listings and export.
    section = records[start:start + 24]
    del records[start:start + 24]
    records.extend(section)
    proofs.append(b"".join(records))
    cut = pick(len(records) - 6)
    del records[cut:cut + 6]
    proofs.append(b"".join(records))
    proofs.append(proofs[-1].replace(b"\n", b"\r\n"))
    proofs.append(proofs[-1])  # Reopen the same export for a final check.
    return {"Catalog proof spacing and glyph checks": tuple(proofs)}
