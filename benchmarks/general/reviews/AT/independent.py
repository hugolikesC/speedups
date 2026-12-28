"""Compare fixed and adaptive checkpoint grids on ordered scanline queries."""

from collections import Counter, OrderedDict
from random import Random


SEEDS = (37, 83, 109)
COLUMNS = 4
BUDGET = 32
HEIGHT = 1024
MODES = ("direct", "fixed", "grid", "heads", "reserved")
FAMILIES = ("crop", "full", "interior", "sparse", "aligned", "shallow")


class Row:
    def __init__(self, key, start, stride, heads):
        self.key = key
        self.grid = [start]
        self.stride = stride
        self.high = self.pos = 0
        self.tip = self.state = start
        self.heads = OrderedDict() if heads else None


class Views:
    """Bounded replay for immutable states. The fixed variants know the extent."""

    def __init__(self, mode, start, step, extent):
        self.start, self.step = start, step
        self.mode = mode
        self.adaptive = mode in ("grid", "heads")
        self.slots = 24 if mode == "reserved" else BUDGET
        self.stride = 1 if self.adaptive else max(1, (extent + self.slots - 1) // self.slots)
        self.rows = [None] * COLUMNS if mode != "direct" else []
        self.pending = [None] * COLUMNS if self.adaptive else []
        self.cost = Counter()

    def advance(self, key, state, a, b):
        self.cost["spans"] += 1
        self.cost["steps"] += b - a
        for i in range(a, b):
            state = self.step(key, i, state)
        return state

    def sweep(self, key, points):
        self.cost["starts"] += 1
        pos, state = 0, self.start(key)
        result = []
        for t in points:
            state = self.advance(key, state, pos, t)
            result.append(state)
            pos = t
        return tuple(result)

    def make_room(self, row):
        if row.heads and len(row.heads) + len(row.grid) == BUDGET:
            row.heads.popitem(last=False)
            self.cost["fifo_drops"] += 1

    def extend(self, row, t):
        c = self.cost
        if self.adaptive:
            stride = 1 << max(0, t.bit_length() - (BUDGET.bit_length() - 1))
            if stride > row.stride:
                c["released"] += len(row.grid)
                row.grid = row.grid[::stride // row.stride]
                row.stride = stride
                c["copies"] += len(row.grid)
                c["thins"] += 1
        pos, state = row.high, row.tip
        # If the final endpoint lands on a grid boundary, the tip suffices.
        while len(row.grid) < self.slots and (edge := len(row.grid) * row.stride) <= t:
            state = self.advance(row.key, state, pos, edge)
            self.make_room(row)
            row.grid.append(state)
            c["appends"] += 1
            pos = edge
        row.tip = self.advance(row.key, state, pos, t)
        row.high = t
        c["extensions"] += 1
        return row.tip

    def earlier(self, row, t, first):
        c = self.cost
        index, delta = divmod(t, row.stride)
        edge = t - delta
        # An exact hit can save work only on an off-grid, positive replay.
        eligible = (first and row.heads is not None and delta and row.pos != t
                    and len(row.grid) < BUDGET)
        if eligible:
            c["fifo_probes"] += 1
            if t in row.heads:
                c["fifo_hits"] += 1
                return row.heads[t]
        if edge <= row.pos <= t:
            pos, state = row.pos, row.state
            c["cursor"] += 1
        else:
            pos, state = edge, row.grid[index]
            c["reads"] += 1
        state = self.advance(row.key, state, pos, t)
        if eligible:
            self.make_room(row)
            row.heads[t] = state
            c["fifo_writes"] += 1
        return state

    def sample(self, key, points):
        c = self.cost
        c.clear()
        if not points:
            return ()
        c["outputs"] = len(points)
        if self.mode == "direct":
            return self.sweep(key, points)
        lane = key % COLUMNS
        row = self.rows[lane]
        c["probes"] += 1
        if row is None or row.key != key:
            if self.adaptive and self.pending[lane] != key:
                self.pending[lane] = key
                c["declines"] += 1
                return self.sweep(key, points)
            if self.adaptive:
                self.pending[lane] = None
            if row is not None:
                c["evictions"] += 1
                c["released"] += len(row.grid)
                c["fifo_drops"] += len(row.heads or ())
            row = Row(key, self.start(key), self.stride, self.mode in ("heads", "reserved"))
            self.rows[lane] = row
            c["installs"] += 1
            c["starts"] += 1
        result = []
        for j, t in enumerate(points):
            if t > row.high:
                state = self.extend(row, t)
            elif t < row.high:
                state = self.earlier(row, t, j == 0)
            else:
                c["tip_hits"] += 1
                state = row.tip
            row.pos, row.state = t, state
            result.append(state)
        return tuple(result)


def schedule(seed, family):
    rng = Random(seed)
    extent = {"full": HEIGHT - 1, "interior": 1397}.get(family, HEIGHT)
    reach = 96 if family == "shallow" else extent
    requests = []
    for k in range(COLUMNS):
        requests.append((k, (0, 1, 2)))
        requests.append((k, (reach // 4, reach // 2, reach)))
    origins = [tuple(1 + int(rng.random() * (reach - 24)) for _ in range(6))
               for _ in range(COLUMNS)]
    for j in range(48 * COLUMNS):
        key = j % COLUMNS
        if family in ("crop", "full", "interior"):
            first = origins[key][int(6 * rng.random())]
            width = 1 + int(rng.random() * 24)
            points = tuple(range(first, first + width))
        else:
            n = 1 + int(rng.random() * 8)
            step = 32 if family == "aligned" else 1
            points = tuple(sorted(step * int(rng.random() * (1 + reach // step))
                                  for _ in range(n)))
        requests.append((key, points))
    return extent, requests


def image(seed, extent):
    rng = Random(1000 + seed)
    columns = [bytes(int(256 * rng.random()) for _ in range(extent))
               for _ in range(COLUMNS)]

    def start(key):
        return 0

    def step(key, i, state):
        return (3 * state + columns[key][i] + 2) // 4

    # Independent complete-column oracle. Only the harness can see these arrays.
    expected = []
    for column in columns:
        values = [0]
        for pixel in column:
            values.append((3 * values[-1] + pixel + 2) >> 2)
        expected.append(values)
    return start, step, expected


def run(mode, extent, requests, start, step, oracle, frozen=None):
    actual = [0, 0]

    def counted_start(key):
        actual[0] += 1
        return start(key)

    def counted_step(key, i, state):
        actual[1] += 1
        return step(key, i, state)

    engine = Views(mode, counted_start, counted_step, extent)
    other = frozen(start, step) if frozen and mode == "grid" else None
    total, peak, saved, counts = Counter(), 0, [], []
    for key, points in requests:
        actual[:] = [0, 0]
        reply = engine.sample(key, points)
        want = tuple(oracle(key, t) for t in points)
        assert type(reply) is tuple and reply == want
        assert actual == [engine.cost["starts"], engine.cost["steps"]]
        assert actual[1] <= (points[-1] if points else 0)
        if other:
            assert other.sample(key, points) == reply
            assert other.cost["steps"] == actual[1]
        counts.append(actual[1])
        total.update(engine.cost)
        saved.append((reply, want))
        live = 0
        for row in engine.rows:
            if row is not None:
                used = len(row.grid) + len(row.heads or ())
                assert used <= BUDGET
                live += used + 2
        peak = max(live, peak)
    row = None
    del engine, other
    assert all(reply == want for reply, want in saved)
    return total, peak, counts


def stress(frozen):
    # Distinct tags expose ordering errors even if two actual pixels are equal.
    def step(key, i, state):
        assert state == (key, i)
        return key, i + 1

    requests = [(0, ()), (0, (0,)), (0, (1, 32, 32, 33))]
    requests.extend((0, (i, i, 33)) for i in range(1, 32, 2))
    requests.extend([(0, (33, 61, 63)), (0, (62, 64, 65)), (0, (1, 1, 65))])
    requests.extend((key, (0, 2, 3, 3, 91)) for key in (4, 0, 4, 0, 0, 4, 4))
    for mode in MODES:
        total, _, _ = run(mode, 128, requests, lambda key: (key, 0), step,
                          lambda key, t: (key, t), frozen)
        if mode == "heads":
            assert total["fifo_drops"] and total["evictions"]


def main(frozen=None):
    stress(frozen)
    for family in FAMILIES:
        totals = {mode: Counter() for mode in MODES}
        peaks = Counter()
        calls = 0
        for seed in SEEDS:
            extent, requests = schedule(seed, family)
            calls += len(requests)
            start, step, table = image(seed, extent)
            for mode in MODES:
                c, peak, counts = run(mode, extent, requests, start, step,
                                      lambda key, t: table[key][t], frozen)
                totals[mode].update(c)
                peaks[mode] = max(peak, peaks[mode])
                if mode == "grid":
                    original = counts
                if mode == "heads":
                    assert all(a <= b for a, b in zip(counts, original))
        print(family, calls, "calls per method")
        for mode in MODES:
            print(" ", mode, "peak refs", peaks[mode], dict(totals[mode]))


if __name__ == "__main__":
    main()
