"""Run python3 -B independent.py [directory containing the original experiment.py]."""

from dataclasses import dataclass
from random import Random

WIDTH = 16
LIMIT = 4
N = 384
WORDS = 16


@dataclass
class Counts:
    calls: int = 0
    reads: int = 0
    visits: int = 0
    advances: int = 0
    pushes: int = 0
    peak: int = 0
    polls: int = 0
    tests: int = 0
    promotions: int = 0
    migrations: int = 0
    hot_writes: int = 0
    added: int = 0
    retired: int = 0
    maps: int = 0


class Block:
    def __init__(self, epoch):
        self.dirty = (1 << WIDTH) - 1
        self.values = [None] * WIDTH
        self.hot = {}
        self.seen = epoch


class Routed:
    """Keep subscriptions, fire once, or promote popular keys on discovery."""

    def __init__(self, cells, fn, policy):
        assert policy in ("keep", "once", "promote")
        self.policy = policy
        self.cells = list(cells)
        self.fn = fn
        self.blocks = {}
        self.routes = [None] * len(cells)
        self.epoch = 0
        self.w = Counts()

    def _edit(self, key):
        route = self.routes[key]
        w = self.w
        if type(route) is int:
            self.epoch += 1
            self.routes[key] = self.epoch
            w.hot_writes += 1
        elif route:
            w.peak = max(w.peak, len(route))
            w.pushes += len(route)
            for block, mask in route.items():
                block.dirty |= mask
            if self.policy != "keep":
                # Every subscriber is now dirty. Reattach only on actual reads.
                w.retired += len(route)
                route.clear()

    def _repair(self, block, mode, base, bits):
        w = self.w

        def read(key):
            w.reads += 1
            route = self.routes[key]
            if route is None:
                route = self.routes[key] = {}
                w.maps += 1
            if type(route) is int:
                dest, index = block.hot, key
                old = dest.get(index, 0)
            else:
                dest, index = route, block
                old = route.get(block, 0)
                if self.policy == "promote" and not old:
                    w.tests += 1
                    if len(route) == LIMIT:
                        # All pre-promotion writes have already been delivered.
                        self.routes[key] = 0
                        w.promotions += 1
                        w.migrations += len(route)
                        for prior, mask in route.items():
                            prior.hot[key] = mask
                        dest, index = block.hot, key
            if not old & bit:
                dest[index] = old | bit
                w.added += 1
            return self.cells[key]

        while bits:
            bit = bits & -bits
            offset = bit.bit_length() - 1
            w.calls += 1
            block.values[offset] = self.fn(base + offset, mode, read)
            block.dirty ^= bit
            bits ^= bit

    def apply(self, mode, edits, lo, hi):
        for key, value in edits:
            if self.cells[key] != value:
                self.cells[key] = value
                self._edit(key)
        out = []
        while lo < hi:
            self.w.visits += 1
            start = lo % WIDTH
            base = lo - start
            stop = min(WIDTH, hi - base)
            key = mode, base
            block = self.blocks.get(key)
            if block is None:
                block = self.blocks[key] = Block(self.epoch)
            if self.policy == "promote" and block.seen != self.epoch:
                self.w.advances += 1
                for source, mask in block.hot.items():
                    self.w.polls += 1
                    if self.routes[source] > block.seen:
                        block.dirty |= mask
                block.seen = self.epoch
            wanted = (1 << stop) - (1 << start)
            if block.dirty & wanted:
                self._repair(block, mode, base, block.dirty & wanted)
            out.extend(block.values[start:stop])
            lo = base + stop
        return tuple(out)

    def retained(self):
        cold = sum(len(r) for r in self.routes if type(r) is dict)
        hot = sum(len(b.hot) for b in self.blocks.values())
        return len(self.routes), len(self.blocks) * WIDTH, cold, hot


def _inputs(seed):
    rng = Random(seed)
    variants = tuple(tuple(1 + int(10 * rng.random()) for _ in range(WORDS))
                     for _ in range(2 * N))

    def layout(i, mode, read):
        # Greedy line ends for a paragraph under a shared width and two spacings.
        width = read(0)
        paragraph = variants[2 * i + read(i + 1)]
        used = 0
        ends = []
        for position, size in enumerate(paragraph):
            gap = 1 + mode if used else 0
            if used + gap + size > width:
                ends.append(position)
                used, gap = 0, 0
            used += gap + size
        return i, tuple(ends), len(paragraph)

    cells = (30,) + (0,) * N
    full = (0, (), 0, N)
    # Alternate views, resize the document, and edit individual paragraphs.
    trace = [full, (1, (), 0, N)]
    state = list(cells)
    for step in range(64):
        edits = []
        if step % 8 == 0:
            state[0] = 20 + (state[0] - 20 + 7) % 23
            edits.append((0, state[0]))
        for _ in range(1 + int(rng.random() * 3)):
            key = 1 + int(rng.random() * N)
            state[key] ^= 1
            edits.append((key, state[key]))
        size = (1, 19, 3, 61, 117, 31, 7, 96)[step % 8]
        lo = int(rng.random() * (N - size + 1))
        trace.append((step % 2, tuple(edits), lo, lo + size))
    yield "layout", cells, layout, trace

    # Matched off-screen bursts. Only the burst length changes between cases.
    bursts = []
    half = N // 2
    for _ in range(24):
        pool = list(range(half + 1, N + 1))
        keys = tuple(pool.pop(int(rng.random() * len(pool))) for _ in range(33))
        bursts.append((keys, int(8 * rng.random()), half - int(8 * rng.random())))
    for gap in (31, 32, 33):
        state = list(cells)
        trace = [full]
        for keys, lo, hi in bursts:
            edits = []
            for key in keys[:gap]:
                state[key] ^= 1
                edits.append((key, state[key]))
            trace.append((0, tuple(edits), lo, hi))
        yield "gap" + str(gap), cells, layout, trace

    def regional(i, mode, read):
        base = 8 * (i // half)
        return i, tuple(read(base + j) for j in range(8))

    # Two regions with disjoint popular keys. Only the hidden region changes.
    trace = [full]
    for step in range(24):
        key = 8 + int(rng.random() * 8)
        trace.append((0, ((key, step + 1),), 0, half))
    yield "regions", (0,) * 16, regional, trace


def _run(cells, fn, trace, frozen):
    variants = [(p, Routed(cells, fn, p)) for p in ("keep", "once", "promote")]
    if frozen is not None:
        variants.append(("journal", frozen(cells, fn)))
    state = list(cells)
    rows = edits = changes = reads = 0
    saved = []

    def direct_read(key):
        nonlocal reads
        reads += 1
        return state[key]

    for step, request in enumerate(trace):
        mode, writes, lo, hi = request
        for key, value in writes:
            edits += 1
            changes += state[key] != value
            state[key] = value
        reference = tuple(fn(i, mode, direct_read) for i in range(lo, hi))
        rows += len(reference)
        for name, engine in variants:
            actual = engine.apply(*request)
            if type(actual) is not tuple or actual != reference:
                raise AssertionError((name, step, request))
            if step in (0, 1, 4, 16, 23):
                saved.append((name, actual, reference))

    results = {}
    for name, engine in variants:
        w = engine.w
        if name == "promote":
            assert w.peak <= LIMIT
        if name != "journal":
            assert w.calls <= rows
            assert w.migrations == LIMIT * w.promotions
            for route in engine.routes:
                if type(route) is dict and name == "promote":
                    assert len(route) <= LIMIT
        results[name] = w, engine.retained()
    del variants, engine
    for name, actual, reference in saved:
        assert actual == reference, name
    return (len(trace), rows, reads, edits, changes), results


def _adversarial(seed, frozen):
    # Promote a source mid-query, with older subscriptions in other modes.
    # Then vary the conditional read set and revisit rows after empty ranges.
    def dynamic(i, mode, read):
        s = read(0)
        if (s + i) % 5 == 1:
            return None
        k = 1 + (s + mode + i) % 10
        return (i, read(k), read(k), read(1 + read(k) % 10))

    rng = Random(seed)
    trace = [(0, (), 0, 32), (1, (), 0, 32), (1, (), 32, 33),
             (0, ((0, 1),), 0, 0), (0, (), 5, 6), (0, (), 0, 32),
             (1, ((0, 2), (0, 0)), 0, 65)]
    for step in range(120):
        size = (0, 1, 3, 2, 5, 0, 33)[step % 7]
        writes = tuple((int(rng.random() * 11), int(rng.random() * 13))
                       for _ in range(size))
        lo = int(rng.random() * 66)
        hi = lo + int(rng.random() * (66 - lo))
        trace.append((int(3 * rng.random()), writes, lo, hi))
    _, results = _run(tuple(range(11)), dynamic, trace, frozen)
    assert results["promote"][0].promotions > 0


def main(frozen=None):
    for seed in (173, 941):
        _adversarial(seed, frozen)
        for label, cells, fn, trace in _inputs(seed):
            totals, results = _run(cells, fn, trace, frozen)
            print(seed, label, "requests/rows/direct reads/edits/changes", totals)
            for name, (counts, space) in results.items():
                print(" ", name, counts, "retained", space)
    print("ok")


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import Tiles
        main(Tiles)
    else:
        main()
