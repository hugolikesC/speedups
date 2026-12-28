"""Bounded reuse of deterministic computations through their actual cell reads."""

from dataclasses import dataclass

LIMIT = 4
TRIAL = 2
KEPT = 4
MISSES = 12
SKIP = 36


@dataclass
class Counts:
    rows: int = 0
    active: int = 0
    outputs: int = 0
    calls: int = 0
    reads: int = 0
    hits: int = 0
    probes: int = 0
    checks: int = 0
    recorded: int = 0
    edits: int = 0
    shifts: int = 0
    evictions: int = 0
    promotions: int = 0
    skipped: int = 0
    oversize: int = 0
    peak: int = 0


def direct(kernel, row, counts, trace=None):
    """Evaluate from scratch, optionally retaining at most LIMIT + 1 reads."""
    def read(index):
        value = row[index]
        counts.reads += 1
        if trace is not None and len(trace) <= LIMIT:
            trace.append((index, value))
            counts.recorded += 1
        return value

    counts.calls += 1
    return kernel(read)


class Reuse:
    """Bind one pure kernel to a bounded cache. The LRU mode is a comparator."""

    def __init__(self, kernel, counts, *, lru=False):
        self.kernel = kernel
        self.counts = counts
        self.lru = lru
        self.tables = ([],) if lru else ([], [])
        self.misses = self.skip = 0

    def _remove(self, table, pos):
        self.counts.edits += 1
        self.counts.shifts += len(table) - 1 - pos
        return table.pop(pos)

    def _append(self, table, cap, item):
        if len(table) == cap:
            # Keep one trial alive across several distinct misses. Replacing
            # the oldest on every miss would lose even a three-key cycle.
            pos = 0
            if (not self.lru and table is self.tables[1]
                    and (self.misses + 1) % (KEPT + TRIAL)):
                pos = cap - 1
            self._remove(table, pos)
            self.counts.evictions += 1
        table.append(item)
        self.counts.edits += 1

    def __call__(self, row):
        c = self.counts
        if self.skip:
            self.skip -= 1
            c.skipped += 1
            return direct(self.kernel, row, c)

        for table in self.tables:
            for pos in range(len(table) - 1, -1, -1):
                trace, result = table[pos]
                c.probes += 1
                for index, wanted in trace:
                    c.checks += 1
                    if row[index] != wanted:
                        break
                else:
                    c.hits += 1
                    self.misses = 0
                    if self.lru and pos != len(table) - 1:
                        item = self._remove(table, pos)
                        self._append(table, KEPT + TRIAL, item)
                    elif not self.lru and table is self.tables[1]:
                        item = self._remove(table, pos)
                        self._append(self.tables[0], KEPT, item)
                        c.promotions += 1
                    return result

        fresh = []
        result = direct(self.kernel, row, c, fresh)
        if len(fresh) <= LIMIT:
            cap = KEPT + TRIAL if self.lru else TRIAL
            self._append(self.tables[-1], cap, (fresh, result))
            c.peak = max(c.peak, sum(map(len, self.tables)))
        else:
            c.oversize += 1
        if not self.lru:
            self.misses += 1
            if self.misses == MISSES:
                self.misses = 0
                self.skip = SKIP
        return result


def emit(batch, evaluate, counts, *, fuse=True):
    """Compute only demanded outputs, in the original row and port order."""
    output = []
    for row, ports in batch:
        counts.rows += 1
        if not ports:
            continue
        counts.active += 1
        if fuse:
            shared = evaluate(row)
        for port in ports:
            value = shared if fuse else evaluate(row)
            output.append((row[0], port, value + (port + 1) * row[1]))
            counts.outputs += 1
    return output


# Three bounded kernels. Their common selector can change the read path.
GRID = tuple((x, y) for x in range(4, 64, 8) for y in range(4, 64, 8))
WORDS = (5, 4, 9, 3, 6, 1, 11, 6, 3, 2, 8, 5, 8, 5, 4, 10) * 4
DEMAND = (10, 5, 8, 7, 15, 0, 8, 2, 12, 9, 11, 6, 8, 13, 7, 9) * 4


def settings(read):
    start = 3 + 3 * read(2)
    return read(start), read(start + 1), read(start + 2)


def coverage(read):
    x, y, radius = settings(read)
    squared = radius * radius
    return sum((u - x)**2 + (v - y)**2 <= squared for u, v in GRID)


def wrap(read):
    width, scale, gap = settings(read)
    width += 80
    lines, used = 1, 0
    for word in WORDS:
        length = word * (1 + scale % 5)
        if used and used + gap + length > width:
            lines += 1
            used = 0
        used += length + (gap if used else 0)
    return lines


def stock(read):
    on_hand, threshold, refill = settings(read)
    lost = 0
    for demand in DEMAND:
        if on_hand < threshold:
            on_hand += refill
        served = min(demand, on_hand)
        on_hand -= served
        lost += demand - served
    return lost


def wide(read):
    return sum(read(i) for i in range(9))


def cheap(read):
    return read(2)


BATCHES = 16
ROWS = 2048
STRIDE = 128


def batch(turn, pattern):
    """Relabel active rows every call and give every row a fresh serial."""
    offset = (7 * turn) % STRIDE
    for pos in range(ROWS):
        j, r = divmod(pos, STRIDE)
        slot = ((j + 5 * turn) % (ROWS // STRIDE)) * STRIDE + (r-offset) % STRIDE
        serial = turn * ROWS + pos
        noise = (serial, serial + 1, serial + 2)
        if r != offset or pattern == "empty":
            yield (slot, serial, 0) + noise + noise, ()
            continue
        t = turn * (ROWS // STRIDE) + j
        if pattern == "late":
            bank, triple = 0, (25, 19, t + 1)
        else:
            if pattern == "cycle":
                key = t % 3
            elif pattern == "pairs":
                key = (t // 2) % 5
            elif pattern == "mixed" and j >= 9:
                key = 10 + t
            else:
                key = (j // 2 + turn) % 4
            bank = key % 2
            triple = (10 + key % 41, 8 + key % 19, 12 + key % 23)
        cells = noise + triple if bank else triple + noise
        yield (slot, serial, bank) + cells, ((1,) if t % 2 else (0, 2, 3))


def compare(kernel, pattern):
    names = ("direct", "fused", "lru", "guarded", "reset")
    counts = [Counts() for _ in names]
    methods = (lambda row: direct(kernel, row, counts[0]),
               lambda row: direct(kernel, row, counts[1]),
               Reuse(kernel, counts[2], lru=True), Reuse(kernel, counts[3]))
    for turn in range(BATCHES):
        rows = list(batch(turn, pattern))
        expected = emit(rows, methods[0], counts[0], fuse=False)
        reset = Reuse(kernel, counts[4])
        for method, c in zip((*methods[1:], reset), counts[1:]):
            actual = emit(rows, method, c)
            if actual != expected:
                raise AssertionError((kernel.__name__, pattern, turn))
    for name, c in zip(names, counts):
        assert c.rows == ROWS * BATCHES
        assert c.calls + c.hits == (c.outputs if name == "direct" else c.active)
        assert c.peak <= TRIAL + KEPT
        units = {coverage: len(GRID), wrap: len(WORDS), stock: len(DEMAND)}
        print(kernel.__name__, pattern, name, c.calls * units.get(kernel, 0),
              *vars(c).values())


def main():
    print("kernel input method inner_visits", *vars(Counts()))
    for kernel in (coverage, wrap, stock):
        compare(kernel, "mixed")
    for pattern in ("hot", "late", "cycle", "pairs", "empty"):
        compare(coverage, pattern)
    compare(cheap, "hot")
    compare(wide, "hot")


if __name__ == "__main__":
    main()
