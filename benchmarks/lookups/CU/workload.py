"""Repeated leftmost dark-pixel searches along an 8-bit scanline."""

from random import Random


def _scanline(n, draw):
    # Uneven ridges under a cast shadow, with sensor noise and saturation.
    shadow = n // 3 + draw(n // 8)
    pixels = []
    start = 160 + draw(96)
    bright = False
    while len(pixels) < n:
        stop = 160 + draw(96) if bright else 16 + draw(48)
        width = 12 + draw(57)
        for step in range(1, min(width, n - len(pixels)) + 1):
            level = start + (stop - start) * step // width
            if shadow <= len(pixels) < shadow + n // 4:
                level -= 72
            pixels.append(max(0, min(255, level + draw(9) - 4)))
        start = stop
        bright = not bright
    return tuple(pixels)


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    n = 5120 + draw(1537)
    pixels = _scanline(n, draw)
    requests = []
    survey = 10 + draw(3)
    for batch in range(72 + draw(17)):
        if batch < survey:
            spans = [(0, n), (n, n)] if batch == 0 else []
            count = 56 + draw(21)
            while len(spans) < count:
                width = n // 5 + draw(3 * n // 4 - n // 5 + 1)
                left = draw(n - width + 1)
                spans.append((left, left + width))
        else:
            # Inspect one patch at a time with short, overlapping windows.
            size = 256 + draw(513)
            origin = draw(n - size + 1)
            spans = []
            for _ in range(24 + draw(49)):
                width = draw(32)
                left = origin + draw(size - width + 1)
                spans.append((left, left + width))
        requests.append(tuple(spans))
    return {"strip-local-lows": (pixels, requests)}


_BLOCK = 32


def _block_table(row):
    """Level k covers 2**k consecutive complete blocks at each start."""
    base = []
    for start in range(0, len(row) - _BLOCK + 1, _BLOCK):
        value = min(row[start:start + _BLOCK])
        base.append((value, row.index(value, start, start + _BLOCK)))
    table = [base]
    half = 1
    while 2 * half <= len(base):
        prev = table[-1]
        table.append([min(a, b) for a, b in zip(prev, prev[half:])])
        half *= 2
    return table


class _Strip:
    __slots__ = ("row", "table")

    def __init__(self, spec):
        self.row = bytes(spec)
        self.table = None

    def _wide(self, left, right):
        if self.table is None:
            self.table = _block_table(self.row)

        # Keep both endpoint blocks as nonempty fringes. Width > 2 blocks
        # guarantees at least one complete block strictly between them.
        first = left // _BLOCK + 1
        end = (right - 1) // _BLOCK
        k = (end - first).bit_length() - 1
        level = self.table[k]
        value, pos = min(level[first], level[end - (1 << k)])
        if value == 0:
            # The failed black-pixel probe already ruled out the left fringe.
            return value, pos

        row = self.row
        a, b = first * _BLOCK, end * _BLOCK
        head = min(row[left:a])
        if head <= value:
            value, pos = head, row.index(head, left, a)
        tail = min(row[b:right])
        if tail < value:
            return tail, row.index(tail, b, right)
        return value, pos

    def apply(self, request):
        row = self.row
        find = row.find
        answers = []
        append = answers.append
        for left, right in request:
            width = right - left
            if not width:
                append((None, None))
            elif width == 1:
                append((row[left], left))
            elif width > _BLOCK and (hit := find(0, left, min(right, left + 256))) >= 0:
                # Clipped black is the lowest possible intensity.
                append((0, hit))
            elif width <= 2 * _BLOCK:
                value = min(row[left:right])
                append((value, find(value, left, right)))
            else:
                append(self._wide(left, right))
        return tuple(answers)


def special(spec):
    return _Strip(spec)
