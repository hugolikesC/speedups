"""Exact threshold decisions with ordered, demand-driven refresh."""

from heapq import heappop, heappush


class Direct:
    """Evaluate in row order and stop as soon as the threshold is decided."""

    def __init__(self, rows, score, bound):
        self.rows = list(rows)
        self.score = score
        self.bound = bound
        self.setup = self.calls = self.tests = 0
        self.low, self.high = 0, len(self.rows) * bound

    def _decide(self, target):
        while True:
            self.tests += 1
            if self.low >= target:
                return True
            self.tests += 1
            if self.high < target:
                return False
            value = self._next()
            self.calls += 1
            self.low += value
            self.high -= self.bound - value

    def _next(self):
        i = self.cursor
        self.cursor += 1
        return self.score(self.rows[i])

    def apply(self, edits, target):
        for i, row in edits:
            self.rows[i] = row
        self.low, self.high = 0, len(self.rows) * self.bound
        self.cursor = 0
        return self._decide(target)


class Eager:
    """Keep an exact total by evaluating every replacement immediately."""

    def __init__(self, rows, score, bound):
        self.score = score
        self.values = [score(row) for row in rows]
        self.total = sum(self.values)
        self.setup = len(self.values)
        self.calls = self.tests = 0

    def apply(self, edits, target):
        for i, row in edits:
            value = self.score(row)
            self.calls += 1
            self.total += value - self.values[i]
            self.values[i] = value
        self.tests += 1
        return self.total >= target


class Certified(Direct):
    """All unknown rows are either holes in the prefix or its untouched tail."""

    def __init__(self, rows, score, bound):
        super().__init__(rows, score, bound)
        self.prefix = []
        self.heap, self.run = [], []
        self.skipped = 0
        self.reads = self.invalid = self.pushes = self.pops = 0
        self.scanned = self.queued = self.drained = self.merges = self.peak = 0

    def _next(self):
        if self.heap or self.run:
            if self.heap and self.run:
                self.merges += 1
            if self.heap and (not self.run or self.heap[0] < self.run[-1]):
                i = heappop(self.heap)
                self.pops += 1
            else:
                i = self.run.pop()
                self.drained += 1
            value = self.score(self.rows[i])
            self.prefix[i] = value
        else:
            value = self.score(self.rows[len(self.prefix)])
            self.prefix.append(value)
            self.peak = max(self.peak, len(self.prefix))
        return value

    def apply(self, edits, target):
        size = len(self.prefix)
        dense = 2 * len(edits) >= size
        before = self.invalid
        for i, row in edits:
            self.rows[i] = row
            if i >= size:
                continue
            self.reads += 1
            old = self.prefix[i]
            if old is None:
                continue
            self.low -= old
            self.high += self.bound - old
            self.prefix[i] = None
            self.invalid += 1
            if not dense:
                heappush(self.heap, i)
                self.pushes += 1
        if dense and self.invalid != before:
            # Rebuild only the ordering. Even many writes to one row leave
            # every other score intact. Reverse order enables constant-time pop.
            self.heap.clear()
            self.run.clear()
            self.run.extend(i for i in range(size - 1, -1, -1)
                            if self.prefix[i] is None)
            self.scanned += size
            self.queued += len(self.run)
        self.peak = max(self.peak, size + len(self.heap) + len(self.run))
        before_calls = self.calls
        answer = self._decide(target)
        self.skipped += int(self.calls == before_calls)
        return answer


def wraps(words):
    """Greedy lines for nonempty paragraphs of up to 12 words, width 24."""
    lines, used = 1, 0
    for width in words:
        if used + bool(used) + width > 24:
            lines, used = lines + 1, 0
        used += bool(used) + width
    return lines


def fillable(stock):
    """Can one warehouse supply every component of a kit?"""
    return int(all(q >= need for q, need in zip(stock, (2, 1, 3, 2, 1))))


def clipped(tile):
    """Count pixels exceeding display range after an integer gain adjustment."""
    return sum(5 * pixel > 4 * 255 for pixel in tile)


def _series(row, targets):
    rows = tuple(row(i) for i in range(128))
    frames = []
    for t in range(64):
        edits = tuple(((11*t + 37*j) % 128, row(128 + 13*t + j))
                      for j in range(8 if t else 0))
        frames.append((edits, targets[(t // 8) % len(targets)]))
    return rows, frames


def _pivot(t, i):
    # Among the first 127 rows exactly 63 contribute. The final row decides.
    bit = (i + t) % 127 < 63 if i < 127 else t % 2
    return 2 * (128*t + i) + int(bit)


def examples():
    def paragraph(i):
        return tuple(1 + (i*17 + j*7 + i*j) % 12 for j in range(5 + i % 8))

    def warehouse(i):
        return tuple((i*(2*j+1) + j*j + i//7) % 12 for j in range(5))

    def tile(i):
        return tuple((i*83 + j*37 + i*j) % 256 for j in range(16))

    yield "layout", wraps, 12, *_series(paragraph, (160, 690))
    yield "inventory", fillable, 1, *_series(warehouse, (24, 104))
    yield "exposure", clipped, 16, *_series(tile, (140, 980))
    rows = tuple(_pivot(0, i) for i in range(128))
    for name, indices in (("one-pivot", (127,)), ("dense", range(128))):
        frames = [((), 64)]
        for t in range(1, 64):
            frames.append((tuple((i, _pivot(t, i)) for i in indices), 64))
        yield name, lambda row: row % 2, 1, rows, frames


def compare(score, bound, rows, frames):
    d, e, c = (cls(rows, score, bound) for cls in (Direct, Eager, Certified))
    current = list(rows)
    replies = []
    versions = len(rows)
    for edits, target in frames:
        versions += len({i for i, row in edits})
        for i, row in edits:
            current[i] = row
        expected = sum(map(score, current)) >= target
        replies.append(expected)
        before_d, before_c = d.calls, c.calls
        for engine in (d, e, c):
            if engine.apply(edits, target) is not expected:
                raise AssertionError((type(engine).__name__, len(replies), expected))
        if c.calls - before_c > d.calls - before_d or c.calls > versions:
            raise AssertionError("callback bound exceeded")
    return tuple(replies), d, e, c


def main():
    print("case N queries edits true | score D E-setup E-update C | tests D E C"
          " | C reads invalid pushes pops scanned queued drained merges peak no-score")
    for name, score, bound, rows, frames in examples():
        replies, d, e, c = compare(score, bound, rows, frames)
        print(name, len(rows), len(replies), e.calls, sum(replies),
              "|", d.calls, e.setup, e.calls, c.calls, "|", d.tests, e.tests, c.tests,
              "|", c.reads, c.invalid, c.pushes, c.pops, c.scanned, c.queued,
              c.drained, c.merges, c.peak, c.skipped)


if __name__ == "__main__":
    main()
