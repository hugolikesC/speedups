"""Ordered counts of commas and line feeds with double-quote toggling."""

import random


def _scan(data):
    parts = data.split(b'"')
    inside = b"".join(parts[1::2])
    ci = inside.count(b",")
    li = inside.count(b"\n")
    return ((len(parts) - 1) & 1, data.count(b",") - ci,
            data.count(b"\n") - li, ci, li)


def _merge(left, right):
    p, co, lo, ci, li = left
    q, x, y, u, v = right
    if p:
        x, y, u, v = u, v, x, y
    return p ^ q, co + x, lo + y, ci + u, li + v


_STEP = 1024
_EVENTS = b'",\n'


class _Special:
    def __init__(self, merge):
        self._merge = merge
        self._blocks = {}
        self._tags = bytes.maketrans(_EVENTS, b"\x01\x02\x04")
        self._skip = bytes(i for i in range(256) if i not in _EVENTS)
        self._ones = int.from_bytes(b"\x01" * (2 * _STEP), "big")

    def _block(self, block):
        if b'"' not in block:
            return 0, block.count(b","), block.count(b"\n"), 0, 0

        events = block.translate(self._tags, self._skip)
        word = int.from_bytes(events, "big")
        parity = word & self._ones
        # Earlier events occupy higher bytes. Double the covered span each pass.
        shift = 8
        while shift < 8 * len(events):
            parity ^= parity >> shift
            shift *= 2

        commas = (word >> 1) & self._ones
        feeds = (word >> 2) & self._ones
        ci = (commas & parity).bit_count()
        li = (feeds & parity).bit_count()
        return (parity & 1, commas.bit_count() - ci, feeds.bit_count() - li,
                ci, li)

    def apply(self, data):
        saved = self._blocks
        current = {}
        total = (0, 0, 0, 0, 0)
        start = 0
        while start < len(data):
            # Prefer a line feed as a repeatable cut after insertions.
            limit = start + 2 * _STEP
            end = data.find(b"\n", start + _STEP - 1, limit) + 1 or limit
            block = data[start:end]
            if block not in saved:
                saved[block] = self._block(block)
            part = saved[block]
            current[block] = part
            total = self._merge(total, part)
            start = end
        self._blocks = current
        return total


def special(scan, merge):
    """Use the application's own block calculation and the supplied merge."""
    return _Special(merge)


_GOODS = (b"glass", b"copper", b"pine", b"paper", b"linen", b"steel")
_NOTES = (b"store flat", b"hold, inspect", b'bin ""B""', b"top\nshelf", b"")


def _rows(pick, size):
    table = bytearray()
    while len(table) < size:
        table.extend(b'%06d,"%s, lot %d",%d,"%s"\n' % (
            pick(1000000), _GOODS[pick(len(_GOODS))], pick(100),
            1 + pick(999), _NOTES[pick(len(_NOTES))]))
    return table


def cases(seed):
    rng = random.Random(seed)

    def pick(n):
        return int(rng.random() * n)

    documents = []
    for _ in range(4):
        data = _rows(pick, 19000 + pick(2001))
        documents.append(bytes(data))
        medium = 500 + pick(1001)
        large = 7000 + pick(6001)
        edits = [
            (0, b'"'), (1, b""), (0, b",\n"), (1, b'"'), (1, b","),
            (0, b""), (0, b'""'), (5, b"check"), (32, b"pending, restock"),
            (0, _rows(pick, 100 + pick(200))), (100 + pick(200), b""),
            (medium, _rows(pick, medium)[:medium]),
            (large, _rows(pick, large)[:large]),
        ]
        while edits:
            remove, insert = edits.pop(pick(len(edits)))
            at = pick(len(data) - remove + 1)
            data[at:at + remove] = insert
            documents.append(bytes(data))
    return {"quote-toggle": (_scan, _merge, documents)}
