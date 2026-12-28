"""Differential scalar-certificate experiment with ordered, immutable cue rows."""

from collections import Counter
from random import Random


LIMIT = 1 << 31
DEPTH = 12
MODES = ("scan", "flat", "tree", "pair", "cursor")
SEEDS = (113, 307)
FIELDS = ("classify", "reads", "tighten", "probes", "joins", "store",
          "sort", "seek", "events", "cross", "order", "keys", "put",
          "stages", "copy")


def _payload(i):
    v = 1000 + i
    for level in range(DEPTH):
        v = (v * (95 + level % 6) + 50) // 100
    return i, v


class _Counted:
    """Record comparisons made by the built-in stable sort."""
    def __init__(self, x, work):
        self.x, self.work = x, work

    def __lt__(self, other):
        self.work["sort"] += 1
        return self.x < other.x


class Engine:
    def __init__(self, n, classify, tick, mode, windows=None):
        self.n, self.classify, self.x, self.mode = n, classify, tick, mode
        self.work = Counter()
        self.memo = [None] * n
        self.out = [None] * n
        self.tracing = mode in ("tree", "flat", "pair")
        if mode == "tree":
            self.bounds = [None] * (4 * n)
            self._walk(1, 0, n, True)
        elif mode == "flat":
            self.bounds = [None] * (n + 1)
            self._flat(True)
        elif mode == "pair":
            self.recent = []
            self._fill(True)
        else:
            for i in range(n):
                self._run(i, True)
            if mode == "cursor":
                self._prepare(windows)
        if mode != "pair":
            self._publish()
        self.setup, self.work = self.work, Counter()

    def _publish(self):
        self.answer = tuple(self.out)
        self.work["copy"] += self.n

    def _put(self, i, on):
        if on and self.memo[i] is None:
            self.memo[i] = _payload(i)
            self.work["stages"] += DEPTH
        self.out[i] = self.memo[i] if on else None
        self.work["put"] += 1

    def _less(self, cut):
        self.work["reads"] += 1
        result = self.x < cut
        if self.tracing:
            self.work["tighten"] += 1
            if result:
                self.hi = min(self.hi, cut)
            else:
                self.lo = max(self.lo, cut)
        return result

    def _run(self, i, initial):
        self.lo, self.hi = 0, LIMIT
        self.work["classify"] += 1
        on = self.classify(i, self._less)
        if not initial:
            self.work["keys"] += 1
        if initial or on != (self.out[i] is not None):
            self._put(i, on)
        return self.lo, self.hi

    def _holds(self, interval):
        self.work["probes"] += 1
        return self.x < interval[1] if self.forward else self.x >= interval[0]

    def _join(self, a, b):
        self.work["joins"] += 1
        return max(a[0], b[0]), min(a[1], b[1])

    def _flat(self, initial):
        if not initial and self._holds(self.bounds[0]):
            return
        total = None
        for i in range(self.n):
            if initial or not self._holds(self.bounds[i + 1]):
                self.bounds[i + 1] = self._run(i, initial)
                self.work["store"] += 1
            b = self.bounds[i + 1]
            total = b if total is None else self._join(total, b)
        self.bounds[0] = total
        self.work["store"] += 1

    def _walk(self, node, left, right, initial):
        if not initial and self._holds(self.bounds[node]):
            return
        if right - left == 1:
            fresh = self._run(left, initial)
        else:
            mid = (left + right) // 2
            self._walk(2 * node, left, mid, initial)
            self._walk(2 * node + 1, mid, right, initial)
            fresh = self._join(self.bounds[2 * node], self.bounds[2 * node + 1])
        self.bounds[node] = fresh
        self.work["store"] += 1

    def _fill(self, initial):
        # FIFO by fill time. The mutable row still represents the latest fill.
        total = None
        before = self.work["put"]
        for i in range(self.n):
            b = self._run(i, initial)
            total = b if total is None else self._join(total, b)
        if self.work["put"] != before:
            self._publish()
        else:
            self.answer = self.recent[-1][1]
        if len(self.recent) == 2:
            self.recent.pop(0)
        self.recent.append((total, self.answer))
        self.work["store"] += 1

    def _lookup(self):
        for (lo, hi), answer in reversed(self.recent):
            self.work["probes"] += 1
            if self.x >= lo:
                self.work["probes"] += 1
                if self.x < hi:
                    self.answer = answer
                    return
        self._fill(False)

    def _prepare(self, windows):
        self.events = [(t, i) for i, pair in enumerate(windows) for t in pair]
        self.work["events"] += len(self.events)
        self.events.sort(key=lambda event: _Counted(event[0], self.work))
        lo, hi = 0, len(self.events)
        while lo < hi:
            m = (lo + hi) // 2
            self.work["seek"] += 1
            if self.events[m][0] <= self.x:
                lo = m + 1
            else:
                hi = m
        self.pos = lo

    def _advance(self):
        # Cancelling two crossings avoids publishing an intermediate state.
        flipped = set()
        stop = len(self.events) if self.forward else 0
        while self.pos != stop:
            tick, i = self.events[self.pos if self.forward else self.pos - 1]
            self.work["seek"] += 1
            if (tick > self.x if self.forward else tick <= self.x):
                break
            self.pos += 1 if self.forward else -1
            self.work["cross"] += 1
            if i in flipped:
                flipped.remove(i)
            else:
                flipped.add(i)
        if len(flipped) * 8 > self.n:
            self.work["order"] += self.n
            lanes = (i for i in range(self.n) if i in flipped)
        else:
            self.work["order"] += len(flipped)
            lanes = sorted(flipped, key=lambda i: _Counted(i, self.work))
        for i in lanes:
            self._put(i, self.out[i] is None)

    def apply(self, tick):
        if tick == self.x:
            return self.answer
        self.forward = tick > self.x
        self.x = tick
        if self.mode == "pair":
            self._lookup()
            return self.answer
        before = self.work["put"]
        if self.mode == "tree":
            self._walk(1, 0, self.n, False)
        elif self.mode == "flat":
            self._flat(False)
        elif self.mode == "cursor":
            self._advance()
        else:
            for i in range(self.n):
                self._run(i, False)
        if before != self.work["put"]:
            self._publish()
        return self.answer


def cases(seed):
    rng = Random(seed)
    n = 256
    windows = [(512 * i + rng.randrange(128), 512 * (i + n) + rng.randrange(128))
               for i in range(1, n + 1)]
    ticks = [a + rng.randrange(128) for a, _ in windows[:96]]
    anchor = windows[n // 2][0]
    rng.shuffle(windows)
    yield "walk", windows, 0, ticks
    yield "quiet", windows, anchor, [anchor + i for i in range(1, 97)]
    yield "jump", windows, 0, [300000 + t if t % 2 else t for t in range(1, 97)]
    yield "tied", [(1000, 2000)] * n, 0, [
        1100 + t if t % 2 else t for t in range(1, 97)]
    clips = []
    for _ in range(n):
        start = rng.randrange(4096)
        clips.append((start, start + rng.randrange(1, 289)))
    playhead = 1100
    path = []
    for t in range(96):
        change = rng.randrange(200, 851) if t % 23 == 0 else rng.randrange(1, 12)
        playhead = (playhead + (change if rng.randrange(3) else -change)) % 4096
        path.append(playhead)
    yield "scrub", clips, 1100, path


class _Checked(Engine):
    """Independently assert the order of row writes, including initialization."""
    last_index = -1

    def apply(self, tick):
        self.last_index = -1
        return super().apply(tick)

    def _put(self, i, on):
        assert i > self.last_index
        self.last_index = i
        super()._put(i, on)


def compare(windows, start, path):
    def classify(i, less):
        a, b = windows[i]
        return not less(a) and less(b)

    payloads = [_payload(i) for i in range(len(windows))]

    def oracle(x):
        return tuple(payloads[i] if a <= x < b else None
                     for i, (a, b) in enumerate(windows))

    engines = [_Checked(len(windows), classify, start, m, windows if m == "cursor" else None)
               for m in MODES]
    saved = []
    for x in [start, *path]:
        expected = oracle(x)
        replies = [e.apply(x) for e in engines]
        assert all(r == expected for r in replies), x
        saved.append((expected, replies))
    counts = [(e.setup, e.work) for e in engines]
    del engines
    for expected, replies in saved:
        assert all(r == expected for r in replies)
    return counts


def comparisons(counts):
    """Only integer order tests on ticks, bounds and sort keys."""
    return 2 * counts["joins"] + sum(
        counts[k] for k in ("reads", "tighten", "probes", "sort", "seek"))


def main():
    # Coincident events, both directions, repeated ticks and uneven tree sizes.
    for a in range(4):
        for b in range(4):
            compare([(0, 1), (1, 3), (1, 2)], a, [b, b, a])
    # A branching reader that cannot be represented by one active window.
    def outside(i, less):
        return less(i) or not less(i + 3)

    for mode in ("scan", "flat", "tree", "pair"):
        engine = _Checked(5, outside, 0, mode)
        for t in (9, 0, 4, 0, 9, 4, 1, 3, 2, 5):
            assert engine.apply(t) == tuple(
                None if i <= t < i + 3 else _payload(i) for i in range(5))
    totals = {}
    for seed in SEEDS:
        for name, windows, start, path in cases(seed):
            for m, (setup, work) in zip(MODES, compare(windows, start, path)):
                for phase, counts in (("setup", setup), ("updates", work)):
                    totals.setdefault((name, phase, m), Counter()).update(counts)
    print("case phase mode", *FIELDS, "comparisons")
    for key, counts in totals.items():
        print(*key, *(counts[field] for field in FIELDS), comparisons(counts))


if __name__ == "__main__":
    main()
