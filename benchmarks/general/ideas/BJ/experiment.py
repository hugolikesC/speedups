"""Demand caching on immutable source spans. Run directly for the comparison."""

from dataclasses import dataclass
from operator import add
from random import Random


@dataclass
class Counts:
    calls: int = 0
    visits: int = 0
    labels: int = 0
    eligible: int = 0
    trials: int = 0
    admits: int = 0
    evicts: int = 0
    allocated: int = 0
    released: int = 0
    probes: int = 0
    hits: int = 0
    conflicts: int = 0
    paused: int = 0
    reprieves: int = 0


class Direct:
    def __init__(self, scan, zero=0, join=add):
        self.scan, self.zero, self.join = scan, zero, join
        self.c = Counts()

    def read(self, data, lo, hi, state):
        self.c.calls += 1
        self.c.visits += hi - lo
        return self.scan(data, lo, hi, state)

    def consume(self, data, label, lo, hi, state, total):
        state, part = self.read(data, lo, hi, state)
        return state, self.join(total, part)

    def apply(self, request):
        state, spans = request
        total = self.zero
        for (data, label), lo, hi in spans:
            if lo < hi:
                state, total = self.consume(data, label, lo, hi, state, total)
        return state, total


@dataclass(frozen=True, eq=False, slots=True)
class _Label:
    lane: int


@dataclass(slots=True)
class _Lane:
    trial: tuple = ()
    owner: object = None
    base: int = 0
    rows: tuple | list = ()
    pause: int = 0
    recent: bool = False


class Memo(Direct):
    def __init__(self, scan, zero=0, join=add, *, lanes=4, width=32, page=64):
        super().__init__(scan, zero, join)
        self.lanes = [_Lane() for _ in range(lanes)]
        self.width, self.page = width, page

    def source(self, data):
        """Wrap once per immutable buffer. Only the label enters the cache."""
        label = _Label(self.c.labels % len(self.lanes))
        self.c.labels += 1
        return data, label

    def consume(self, data, label, lo, hi, state, total):
        page = self.page
        first, stop = (lo + page - 1) // page, hi // page
        if first >= stop:
            return super().consume(data, label, lo, hi, state, total)

        c = self.c
        c.eligible += 1
        lane = self.lanes[label.lane]
        a, b = max(first, lane.base), min(stop, lane.base + len(lane.rows))
        opening = lane.owner is not label or a >= b
        if opening:
            # One whole interval on probation. No per-page work on first sight.
            old = lane.trial
            if not old or old[0] is not label or old[1] >= stop or first >= old[2]:
                lane.trial = (label, first, stop)
                c.trials += 1
                return super().consume(data, label, lo, hi, state, total)
            a = max(first, old[1])
            b = min(stop, old[2], a + self.width)
            if lane.recent:
                lane.recent = False
                lane.trial = (label, a, b)
                c.reprieves += 1
                return super().consume(data, label, lo, hi, state, total)
            c.admits += 1
            if lane.rows:
                c.evicts += 1
                c.released += len(lane.rows)
            c.allocated += b - a
            lane.trial, lane.owner, lane.base = (), label, a
            lane.rows = [None] * (b - a)
            lane.pause = 0
        elif lane.pause:
            lane.pause -= 1
            c.paused += 1
            return super().consume(data, label, lo, hi, state, total)

        if lo < a * page:
            state, total = super().consume(data, label, lo, a * page, state, total)
        reused = False
        for i in range(a, b):
            j = i - lane.base
            row = lane.rows[j]
            c.probes += 1
            if row is not None and row[0] == state:
                c.hits += 1
                reused = True
                _, state, part = row
            else:
                if row is not None:
                    c.conflicts += 1
                start = i * page
                out, part = self.read(data, start, start + page, state)
                lane.rows[j] = (state, out, part)
                state = out
            total = self.join(total, part)
        # Each admitted window is filled in full on its first visit.
        if reused:
            lane.recent = True
        elif not opening and b - a >= 2:
            lane.pause = 3
        if b * page < hi:
            return super().consume(data, label, b * page, hi, state, total)
        return state, total


def breaks(data, lo, hi, cr):
    count = 0
    for i in range(lo, hi):
        v = data[i]
        if v == 13 or (v == 10 and not cr):
            count += 1
        cr = int(v == 13)
    return cr, count


def stock(data, lo, hi, level):
    lost = 0
    for i in range(lo, hi):
        level += data[i]
        if level < 0:
            lost -= level
            level = 0
        elif level > 100:
            level = 100
    return level, lost


def path(data, lo, hi, unused):
    x = y = r = 0
    for i in range(lo, hi):
        op = data[i]
        if op:
            r = (r + op) % 4
        else:
            x += (1, 0, -1, 0)[r]
            y += (0, 1, 0, -1)[r]
    return 0, (x, y, r)


def compose(left, right):
    x, y, r = left
    u, v, t = right
    return x + (u, -v, -u, v)[r], y + (v, u, -v, -u)[r], (r + t) % 4


def edited(wrap, alphabet, initial):
    rng = Random(1)
    n = 2048
    src = wrap(tuple(alphabet[int(rng.random() * len(alphabet))] for _ in range(n)))
    patch = wrap(alphabet)
    full = (src, 0, n)
    requests = []
    for i in range(24):
        k = 1 + (i * 137) % (n - 100)
        left, right = (src, 0, k), (src, k, n)
        if i < 3:
            spans = (full,)
        elif i % 4 == 0:
            spans = (left, (patch, 0, len(alphabet)), right)
        elif i % 4 == 1:
            spans = (left, (src, k + 53, n))
        elif i % 4 == 2:
            spans = (right, left)
        else:
            spans = (left, (src, k, k + 97), (src, k, k + 97), right)
        requests.append((initial, spans))
    return requests


def compare(name, args, build, **settings):
    direct, memo = Direct(*args), Memo(*args, **settings)
    requests = build(memo.source)
    expected = [direct.apply(req) for req in requests]
    actual = [memo.apply(req) for req in requests]
    assert actual == expected, name
    d, c = direct.c, memo.c
    assert d.visits == c.visits + c.hits * memo.page
    assert c.allocated - c.released == sum(len(lane.rows) for lane in memo.lanes)
    print(name, len(requests), sum(len(spans) for _, spans in requests),
          d.visits, c.visits, d.calls, c.calls, c.calls + c.hits,
          c.labels, c.eligible, c.trials, c.admits, c.evicts, c.allocated,
          c.released, c.probes, c.hits, c.conflicts, c.paused, c.reprieves)


def stress(wrap, mode):
    length = 8192 if mode == "oversize" else 2048
    count = {"cold": 24, "pairs": 2, "hot": 7}.get(mode, 1)
    sources = [wrap(tuple(i % 2 * 2 - 1 for i in range(length))) for _ in range(count)]
    requests = []
    for i in range(24):
        src = sources[i] if mode == "cold" else sources[(i // 2) % count]
        if mode == "hot":
            src = sources[0] if i < 6 or i % 3 == 0 else sources[1 + (i - 6) // 3]
        state = 1 + i if mode == "drift" else 1
        spans = ((src, 0, length),)
        if mode == "fragments":
            spans = tuple((src, j, j + 32) for j in range(0, length, 32))
        requests.append((state, spans))
    return requests


def main():
    print("case req spans direct_items memo_items direct_calls memo_calls memo_joins",
          "labels eligible trials admits evicts allocated released probes hits conflicts paused reprieves")
    compare("text", (breaks,), lambda w: edited(w, (65, 66, 13, 10, 67), 0))
    compare("stock", (stock,), lambda w: edited(w, (-18, 15, 8, -3, 7, -11), 50))
    compare("path", (path, (0, 0, 0), compose), lambda w: edited(w, (0, 1, 0, -1), 0))
    for mode in ("cold", "drift", "pairs", "hot", "oversize", "fragments"):
        compare(mode, (stock,), lambda w: stress(w, mode), lanes=1)


if __name__ == "__main__":
    main()
