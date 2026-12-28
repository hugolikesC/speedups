"""Longest in-band interval while repairing one-byte telemetry samples."""

from random import Random

# One non-whitespace symbol for every acceptable reading. Others end a run.
_FLAGS = b" " * 96 + b"x" * 64 + b" " * 96
_EMPTY = (0, 0, 0, 0, 0)
_BLOCK = 1024


def _measure(flags):
    n = len(flags)
    prefix = flags.find(b" ")
    if prefix == -1:
        return n, n, n, n, 0
    suffix = n - 1 - flags.rfind(b" ")
    # All tokens are repetitions of x, so lexical order is length order.
    longest = max(flags.split(), default=b"")
    best = len(longest)
    first = 0 if best == prefix else flags.find(longest, prefix + 1)
    return n, prefix, suffix, best, first


def scan(data):
    return _measure(data.translate(_FLAGS))


def merge(left, right):
    n, prefix, tail, best, first = left
    m, head, suffix, other, offset = right
    if prefix == n:
        prefix += head
    if suffix == m:
        suffix += tail
    # The left winner, bridge and right winner have nondecreasing starts.
    if tail + head > best:
        best, first = tail + head, n - tail
    if other > best:
        best, first = other, n + offset
    return n + m, prefix, suffix, best, first


class _Recorder:
    """The classified log is left followed by the reverse of right."""

    def __init__(self, initial):
        self.left = bytearray()
        self.right = bytearray(initial.translate(_FLAGS))
        self.right.reverse()
        self.front = [_EMPTY]
        self.back = [_EMPTY]
        self.answer = self._report()

    def _report(self):
        left, right = self.left, self.right
        front, back = self.front, self.back
        # Each stack holds cumulative answers at whole blocks from its end.
        i = front[-1][0]
        while i + _BLOCK <= len(left):
            front.append(merge(front[-1], _measure(left[i:i + _BLOCK])))
            i += _BLOCK
        j = back[-1][0]
        while j + _BLOCK <= len(right):
            block = right[j:j + _BLOCK]
            block.reverse()
            back.append(merge(_measure(block), back[-1]))
            j += _BLOCK
        middle = left[i:] + right[j:][::-1]
        return merge(merge(front[-1], _measure(middle)), back[-1])

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        left, right = self.left, self.right
        n, cursor = self.answer[0], len(left)
        patch = data.translate(_FLAGS)
        # A recalibration can change readings without changing any flags.
        if stop - start == len(patch):
            old = left[start:stop]
            if stop > cursor:
                old.extend(right[n - stop:n - start][::-1])
            if old == patch:
                return self.answer

        # Keep only whole blocks contained in the untouched prefix and suffix.
        del self.front[1 + start // _BLOCK:]
        del self.back[1 + (n - stop) // _BLOCK:]
        # Transfer just the gap between the old cursor and this edit.
        if start > cursor:
            left.extend(right[n - start:][::-1])
        elif stop < cursor:
            right.extend(left[stop:][::-1])
        del left[start:]
        del right[n - stop:]
        left.extend(patch)
        self.answer = self._report()
        return self.answer


def special(initial, scan, merge):
    return _Recorder(initial)


def cases(seed: int) -> dict[str, tuple]:
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    def readings(count, level):
        return bytes(level + pick(11) - 5 for _ in range(count))

    # Holds of increasing target duration. Two contain real excursions
    # in late packets, even after the transport faults have been repaired.
    excursions = (2 + pick(6), 9 + pick(5))
    parts, edits = [], []
    offset = 0
    for trial in range(16):
        level = 112 + pick(32)
        half = 3000 + 128 * trial + pick(96)
        skew = pick(501) - 250
        idle = b"\0" * (64 + pick(128)) if trial else b""
        before = idle + readings(half + skew, level)
        after = readings(half - skew, level)
        p = 16 * (1 + pick(2))
        a, b, c, d = (readings(p, level) for _ in range(4))
        # Two duplicates, a compact erasure marker, a missing transmission
        # after b and a full packet of placeholders before d.
        burst = a + a + b"\xff" + b + c + b"\xff" * p + d + d
        parts.extend((before, burst, after))

        missing = readings(p * (1 + pick(2)), level)
        recovered = readings(p, level)
        if trial in excursions:
            j = pick(p)
            recovered = recovered[:j] + b"\xaa" + recovered[j + 1:]
        x = offset + len(before)
        y = x + 4 * p + len(missing)  # placeholders after the earlier repairs
        calibrated = bytes(v + 1 for v in b)
        edits.extend([
            (x + p, x + 2 * p, b""),                 # discard the second a
            (x + p, x + p + 1, readings(p, level)),  # expand the marker
            (x + 3 * p, x + 3 * p, missing),         # delayed transmission
            (x + 2 * p, x + 3 * p, calibrated),      # correct b
            (y, y + p, recovered),                   # replace placeholders
            (y + 2 * p, y + 3 * p, b""),             # discard the second d
        ])
        offset = y + 2 * p + len(after)

    return {"sensor-streak": (b"".join(parts), scan, merge, edits)}
