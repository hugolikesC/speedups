"""Direct baselines for an ordered summary of a mutable byte sequence."""
from bisect import bisect_right
from functools import reduce
from itertools import accumulate


class Whole:
    """A contiguous immutable string and one complete scan after each edit."""
    __slots__ = "doc", "scan", "answer"

    def __init__(self, initial, scan, merge):
        self.doc = initial
        self.scan = scan
        self.answer = scan(initial)

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        doc = self.doc
        # join avoids another copy of the left side of the document.
        self.doc = b"".join((doc[:start], data, doc[stop:]))
        self.answer = self.scan(self.doc)
        return self.answer


class Mutable:
    """Development control with in-place editing and immutable input to the scanner."""
    __slots__ = "doc", "scan", "answer"

    def __init__(self, initial, scan, merge):
        self.doc = bytearray(initial)
        self.scan = scan
        self.answer = scan(initial)

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        self.doc[start:stop] = data
        self.answer = self.scan(bytes(self.doc))
        return self.answer


SIZE = 4096


def _pieces(data):
    return [data[i:i+SIZE] for i in range(0, len(data), SIZE)]


class Blocks:
    """Retain summaries for untouched 4 KiB pieces, merging all pieces in order."""
    __slots__ = "blocks", "parts", "scan", "merge", "ends", "answer"

    def __init__(self, initial, scan, merge):
        self.scan, self.merge = scan, merge
        self.blocks = _pieces(initial)
        self.parts = list(map(scan, self.blocks))
        self._combine()

    def _combine(self):
        self.ends = list(accumulate(map(len, self.blocks)))
        self.answer = reduce(self.merge, self.parts) if self.parts else self.scan(b"")

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        blocks, ends = self.blocks, self.ends
        left = bisect_right(ends, start)
        right = bisect_right(ends, stop)
        lo = ends[left-1] if left else 0
        hi = ends[right-1] if right else 0
        prefix = blocks[left][:start-lo] if start > lo else b""
        suffix = blocks[right][stop-hi:] if stop > hi else b""
        past = right + (stop > hi)
        # Absorb a short remainder at either seam so small insertions cannot
        # leave a growing chain of tiny, adjacent fragments.
        if left and len(blocks[left-1]) < SIZE:
            left -= 1
            prefix = blocks[left] + prefix
        if past < len(blocks) and len(blocks[past]) < SIZE:
            suffix += blocks[past]
            past += 1
        changed = _pieces(b"".join((prefix, data, suffix)))
        blocks[left:past] = changed
        self.parts[left:past] = map(self.scan, changed)
        self._combine()
        return self.answer
