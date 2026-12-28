"""Full-stream controls and independent editors. No package imports."""
from bisect import bisect_left, bisect_right
from functools import reduce
from itertools import accumulate

from scenarios import line, receipt, render


def _balance(rows):
    total = low = 0
    for x in rows:
        total += x
        if total < low:
            low = total
    return total, low


def _robot(rows):
    x = y = d = 0
    for cmd in rows:
        distance = cmd // 4 + 1
        x += (1, 0, -1, 0)[d] * distance
        y += (0, 1, 0, -1)[d] * distance
        d = (d + cmd) % 4
    return x, y, d


def _runs(bits):
    parts = bits.split(b"\0")
    return len(bits), len(parts[0]), len(parts[-1]), max(map(len, parts))


FULL = {
    "invoice": lambda rows: sum(q * cents for q, cents in rows),
    "receipts": lambda rows: sum(map(receipt, rows)),
    "balance": _balance,
    "robot": _robot,
    "monitor": lambda rows: _runs(bytes(rows)),
    "manifest": lambda rows: b"\n".join(rows) + b"\n" if rows else b"",
    "peak": lambda rows: max(rows, default=-1),
}


def fold(name, rows, project, merge, identity):
    if not rows:
        return identity
    values = map(project, rows)
    if name in ("invoice", "receipts"):
        return sum(values)
    if name == "manifest":
        return b"".join(values)
    if name == "peak":
        return max(values)
    return reduce(merge, values)


class Blocks:
    """Cache per-record projections. Rebuild affected block folds and refold the block list."""
    def __init__(self, initial, project, merge, identity):
        self.project, self.merge, self.identity = project, merge, identity
        self.parts, self.totals = [], []
        self.ends = []
        self._replace(0, 0, tuple(map(project, initial)))
        self.answer = self._answer()

    def _answer(self):
        return reduce(self.merge, self.totals) if self.totals else self.identity

    def _replace(self, lo, hi, values):
        count = (len(values) + 63) // 64
        parts = [values[len(values) * i // count:len(values) * (i + 1) // count]
                 for i in range(count)]
        self.parts[lo:hi] = parts
        self.totals[lo:hi] = [reduce(self.merge, p) for p in parts]
        self.ends = list(accumulate(map(len, self.parts)))

    def update(self, edits):
        if not edits:
            return self.answer
        for a, b, incoming in edits:
            values = tuple(map(self.project, incoming))
            if not self.parts:
                self._replace(0, 0, values)
                continue
            lo = min(bisect_right(self.ends, a), len(self.parts) - 1)
            hi = max(lo + 1, bisect_left(self.ends, b) + 1)
            start = self.ends[lo - 1] if lo else 0
            stop = self.ends[hi - 2] if hi > 1 else 0
            middle = self.parts[lo][:a - start] + values + self.parts[hi - 1][b - stop:]
            if 0 < len(middle) < 32:
                if lo:
                    lo -= 1
                    middle = self.parts[lo] + middle
                elif hi < len(self.parts):
                    middle += self.parts[hi]
                    hi += 1
            self._replace(lo, hi, middle)
        self.answer = self._answer()
        return self.answer


class Corrections:
    """Only parse newly supplied lines. Remove the old contribution by subtraction."""
    def __init__(self, initial, parse):
        self.parse = parse
        self.charges = list(map(parse, initial))
        self.answer = sum(self.charges)

    def update(self, edits):
        for a, b, rows in edits:
            amounts = list(map(self.parse, rows))
            self.answer += sum(amounts) - sum(self.charges[a:b])
            self.charges[a:b] = amounts
        return self.answer


class Ledger:
    """Array segment tree for the fixed-size balance workload."""
    def __init__(self, initial):
        self.base = n = 1 << (len(initial) - 1).bit_length()
        self.t, self.low = [0] * (n * 2), [0] * (n * 2)
        self._write(0, initial)
        self.answer = self.t[1], self.low[1]

    def _write(self, offset, rows):
        if not rows:
            return
        t, low = self.t, self.low
        lo = self.base + offset
        stop = lo + len(rows)
        t[lo:stop] = rows
        low[lo:stop] = [x if x < 0 else 0 for x in rows]
        hi = stop - 1
        while lo > 1:
            lo //= 2
            hi //= 2
            for i in range(lo, hi + 1):
                j = 2 * i
                t[i] = t[j] + t[j + 1]
                low[i] = min(low[j], t[j] + low[j + 1])

    def update(self, edits):
        for a, b, rows in edits:
            if b - a != len(rows):
                raise ValueError("ledger expects fixed-width corrections")
            self._write(a, rows)
        return self.t[1], self.low[1]


class Route:
    def __init__(self, initial):
        self.commands = list(initial)
        self.prefix = [(0, 0, 0)]
        self.answer = self._follow(0)

    def _follow(self, start):
        path = self.prefix
        del path[start + 1:]
        x, y, d = path[-1]
        for cmd in self.commands[start:]:
            distance, turn = divmod(cmd, 4)
            if d == 0:
                x += distance + 1
            elif d == 1:
                y += distance + 1
            elif d == 2:
                x -= distance + 1
            else:
                y -= distance + 1
            d = (d + turn) & 3
            path.append((x, y, d))
        return path[-1]

    def update(self, edits):
        start = len(self.commands)
        for a, b, rows in edits:
            start = min(start, a)
            self.commands[a:b] = rows
        return self._follow(start)


class Monitor:
    def __init__(self, initial):
        self.bits = bytearray(initial)
        self.answer = _runs(self.bits)

    def update(self, edits):
        for a, b, rows in edits:
            self.bits[a:b] = bytes(rows)
        if edits:
            self.answer = _runs(self.bits)
        return self.answer


class Manifest:
    def __init__(self, initial):
        self.lines = list(map(render, initial))
        self.answer = b"".join(self.lines)

    def update(self, edits):
        for a, b, rows in edits:
            self.lines[a:b] = map(render, rows)
        if edits:
            self.answer = b"".join(self.lines)
        return self.answer


class Peak:
    def __init__(self, initial):
        self.rows = initial
        self.answer = max(initial, default=-1)

    def update(self, edits):
        for a, b, rows in edits:
            self.rows = rows if not a and b == len(self.rows) else self.rows[:a] + rows + self.rows[b:]
        if edits:
            self.answer = max(self.rows, default=-1)
        return self.answer


SPECIAL = {
    "invoice": lambda rows: Corrections(rows, line),
    "receipts": lambda rows: Corrections(rows, receipt),
    "balance": Ledger,
    "robot": Route,
    "monitor": Monitor,
    "manifest": Manifest,
    "peak": Peak,
}
