"""Ordered range queries over scalar cells and one small shared mode."""

from dataclasses import dataclass

WIDTH = 16
HISTORY = 32
SLOTS = 64


@dataclass
class Work:
    requests: int = 0
    rows: int = 0
    edits: int = 0
    changes: int = 0
    calls: int = 0
    reads: int = 0
    tracked: int = 0
    visits: int = 0
    probes: int = 0
    advances: int = 0
    installs: int = 0
    added: int = 0
    removed: int = 0
    tiles: int = 0
    wraps: int = 0
    spills: int = 0
    bypass: int = 0
    sliced: int = 0


class Direct:
    """fn(row, mode, read) may observe cells only via read(index)."""

    def __init__(self, cells, fn):
        self.cells = list(cells)
        self.fn = fn
        self.w = Work()

    def apply(self, mode, edits, lo, hi):
        w = self.w
        w.requests += 1
        w.rows += hi - lo
        w.edits += len(edits)
        for key, value in edits:
            if self.cells[key] != value:
                self.cells[key] = value
                w.changes += 1
                self._changed(key)
        return self._range(mode, lo, hi)

    def _changed(self, key):
        pass

    def _read(self, key):
        self.w.reads += 1
        return self.cells[key]

    def _direct(self, i, mode):
        self.w.calls += 1
        return self.fn(i, mode, self._read)

    def _range(self, mode, lo, hi):
        return tuple(self._direct(i, mode) for i in range(lo, hi))

    def retained(self):
        return (0, 0, 0, 0)


class Pull(Direct):
    """Mode-aware row cache. Skip dependency checks if no cell changed."""

    def __init__(self, cells, fn):
        super().__init__(cells, fn)
        self.stamps = [0] * len(cells)
        self.rows = {}

    def _changed(self, key):
        self.stamps[key] = self.w.changes

    def _capture(self, i, mode):
        w = self.w
        w.calls += 1
        deps = {}

        def read(key):
            w.tracked += 1
            deps[key] = None
            return self._read(key)

        answer = self.fn(i, mode, read)
        w.installs += 1
        w.added += len(deps)
        return answer, deps

    def _range(self, mode, lo, hi):
        out = []
        w = self.w
        for i in range(lo, hi):
            w.visits += 1
            key = mode, i
            saved = self.rows.get(key)
            if saved is not None:
                value, deps, seen = saved
                if seen == w.changes:
                    out.append(value)
                    continue
                for cell in deps:
                    w.probes += 1
                    if self.stamps[cell] > seen:
                        break
                else:
                    w.advances += 1
                    self.rows[key] = value, deps, w.changes
                    out.append(value)
                    continue
                w.removed += len(deps)
            value, deps = self._capture(i, mode)
            self.rows[key] = value, deps, w.changes
            out.append(value)
        return tuple(out)

    def retained(self):
        edges = sum(len(entry[1]) for entry in self.rows.values())
        return len(self.rows), edges, 0, len(self.stamps)


class _Tile:
    def __init__(self, now):
        self.seen = now
        self.dirty = (1 << WIDTH) - 1
        self.answers = [None] * WIDTH
        self.users = {}
        self.spill = 0
        self.full_hit = False


class Tiles(Direct):
    """Accumulate read masks within a tile. Journal writes once across all modes."""

    def __init__(self, cells, fn, guard=True):
        super().__init__(cells, fn)
        self.bank = {}
        self.log = [None] * HISTORY
        self.guard = guard

    def _changed(self, key):
        self.log[(self.w.changes - 1) % HISTORY] = key

    def _advance(self, tile):
        w = self.w
        if tile.seen == w.changes:
            return 0
        w.advances += 1
        hit = tile.spill
        if w.changes - tile.seen > HISTORY:
            w.wraps += 1
            hit = (1 << WIDTH) - 1
        else:
            for seq in range(tile.seen, w.changes):
                w.probes += 1
                hit |= tile.users.get(self.log[seq % HISTORY], 0)
        # Mark even absent rows before advancing this shared cursor.
        tile.dirty |= hit
        tile.seen = w.changes
        return hit

    def _repair(self, tile, base, mode, bits):
        w = self.w

        def read(key):
            # Keep conservative bits even when the next read set changes.
            w.tracked += 1
            mask = tile.users.get(key, 0)
            if not mask and len(tile.users) == SLOTS:
                # An unindexed source needs a check on *any* future write.
                if not tile.spill & bit:
                    w.spills += 1
                    tile.spill |= bit
            elif not mask & bit:
                w.added += 1
                tile.users[key] = mask | bit
            return self._read(key)

        while bits:
            bit = bits & -bits
            j = bit.bit_length() - 1
            w.calls += 1
            w.installs += 1
            tile.answers[j] = self.fn(base + j, mode, read)
            tile.dirty ^= bit
            bits ^= bit

    def _range(self, mode, lo, hi):
        out = []
        w = self.w
        while lo < hi:
            w.visits += 1
            start = lo % WIDTH
            base = lo - start
            stop = min(hi - base, WIDTH)
            key = mode, base
            tile = self.bank.get(key)
            if tile is None:
                tile = self.bank[key] = _Tile(w.changes)
                w.tiles += 1
            hit = self._advance(tile)
            wanted = (1 << stop) - (1 << start)
            full_hit = hit & wanted == wanted
            if self.guard and full_hit and tile.full_hit:
                # Consecutive full hits suggest churn. Leave those rows dirty.
                w.bypass += stop - start
                for i in range(lo, base + stop):
                    out.append(self._direct(i, mode))
            else:
                if tile.dirty & wanted:
                    self._repair(tile, base, mode, tile.dirty & wanted)
                w.sliced += stop - start
                out.extend(tile.answers[start:stop])
            tile.full_hit = full_hit
            lo = base + stop
        return tuple(out)

    def retained(self):
        bits = sum(m.bit_count() for t in self.bank.values() for m in t.users.values())
        masks = sum(len(t.users) for t in self.bank.values())
        return WIDTH * len(self.bank), bits, masks, len(self.log)


def _listing(i, wholesale, read):
    if not read(4 * i):
        return ("hidden",)
    units = read(4 * i + 1)
    if not units:
        return ("sold out",)
    return "listed", units, read(4 * i + 2 + wholesale)


def _wave(i, envelope, read):
    samples = [read(i + offset) for offset in range(9)]
    if envelope:
        return min(samples), max(samples)
    return sum(samples) // len(samples)


def _workflow(i, strict, read):
    if not read(0):
        return "paused"
    for j in range(2 + 3 * strict):
        parent = 1 + (i * 7 + j * 13) % 43
        if not read(parent):
            return "waiting", parent
    return "ready"


def _cases():
    n = 128
    windows = ((0, n), (0, 7), (24, 92), (0, 60),
               (111, n), (40, 41), (0, 104), (9, 122))
    listing = tuple(x for i in range(n) for x in
                    (int(i % 9 != 0), i % 5, 200 + i, 170 + i))
    wave = tuple((i * 23) % 101 for i in range(n + 8))
    workflow = (1,) + tuple(int(i % 8 != 0) for i in range(43))
    for name, initial, fn in (("listing", listing, _listing),
                              ("wave", wave, _wave),
                              ("workflow", workflow, _workflow)):
        cells = list(initial)
        trace = []
        for t in range(64):
            row = (47 * t + 9) % n
            if name == "listing":
                key = 4 * row + (t // 4) % 4
                cells[key] = 1 - cells[key] if key % 4 == 0 else (cells[key] + 1) % 271
            elif name == "wave":
                key = row + 4
                cells[key] = (cells[key] + 19) % 101
            else:
                key = 0 if t in (24, 28) else 1 + (17 * t) % 43
                cells[key] = 1 - cells[key]
            lo, hi = windows[(t // 2) % len(windows)]
            trace.append((t % 2, ((key, cells[key]),), lo, hi))
        yield name, initial, fn, trace

    # Stress controls: persistent changes, overflows and no reuse.
    hot = [(0, ((0, t + 1),), 0, n) for t in range(16)]
    yield "hot", (0,), lambda i, m, read: i + read(0), hot
    burst = [(0, tuple((j, t) for j in range(n, n + HISTORY + 1)), 0, n)
             for t in range(1, 17)]
    yield "overflow", (0,) * (n + HISTORY + 1), lambda i, m, read: read(i), burst
    def wide(i, mode, read):
        return sum(read(5 * i + j) for j in range(5))

    last = WIDTH * 5
    spare = [(0, ((last, t),), 0, WIDTH) for t in range(1, 17)]
    yield "capacity", (0,) * (last + 1), wide, spare
    cold = [(0, (), i, i + 1) for i in range(0, n, WIDTH)]
    yield "cold", wave, _wave, cold


def demonstrate():
    for name, cells, fn, trace in _cases():
        direct = Direct(cells, fn)
        pull = Pull(cells, fn)
        tiles = Tiles(cells, fn)
        variants = [("direct", direct), ("pull", pull), ("tiles", tiles)]
        if name == "hot":
            variants.append(("unguarded", Tiles(cells, fn, guard=False)))
        if name == "wave":
            # Control: treat the same mode as an ordinary tracked cell.
            mode_key = len(cells)
            def unpartitioned(i, unused, read):
                return fn(i, read(mode_key), read)
            single = Tiles(cells + (0,), unpartitioned)
            variants.append(("one-bank", single))
        for step, request in enumerate(trace):
            expected = direct.apply(*request)
            for label, engine in variants[1:]:
                args = request
                if label == "one-bank":
                    mode, edits, lo, hi = request
                    args = (0, edits + ((mode_key, mode),), lo, hi)
                actual = engine.apply(*args)
                if type(actual) is not tuple or actual != expected:
                    raise AssertionError((name, label, step, expected, actual))
        for label, engine in variants:
            print(name, label, engine.w, "retained", engine.retained())


if __name__ == "__main__":
    demonstrate()
