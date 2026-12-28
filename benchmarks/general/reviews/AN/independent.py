"""Differential stress test on immutable 16 by 16 warehouse floor plans."""

from collections import Counter, deque
from functools import lru_cache
from random import Random

WIDTH = 256
CAP = 16


class Line:
    __slots__ = ("key", "answer", "used", "prefix")

    def __init__(self, key, answer):
        self.key, self.answer, self.used = key, answer, False


def admit(queue, entry, counts):
    """CLOCK replacement. New lines get a second chance only after a hit."""
    victim = None
    if len(queue) == CAP:
        while queue[0].used:
            queue[0].used = False
            queue.rotate(-1)
            counts["rotations"] += 1
        victim = queue.popleft()
        counts["evictions"] += 1
    queue.append(entry)
    counts["admissions"] += 1
    return victim


class Full:
    """Strong competitor. One full-key dictionary lookup per hit."""
    def __init__(self, fn, counts):
        self.fn, self.c = fn, counts
        self.index, self.queue = {}, deque()

    def __call__(self, x):
        self.c["probes"] += 1
        line = self.index.get(x)
        if line is None:
            line = Line(x, self.fn(x))
            victim = admit(self.queue, line, self.c)
            if victim is not None:
                del self.index[victim.key]
            self.index[x] = line
        else:
            line.used = True
            self.c["equal"] += 1
        return line.answer


class Split:
    """A bounded tree of learned byte tests. All keys have the same width."""
    prefix = 0

    def __init__(self, fn, counts):
        self.fn, self.c = fn, counts
        self.root, self.queue = [None], deque()
        self.skip = self.misses = 0

    def locate(self, x, counter):
        # Each internal node is [offset, byte, equal branch, unequal branch].
        parent = edge = None
        here, i = self.root, 0
        depth = 0
        while type(here[i]) is list:
            parent, edge = here, i
            here = here[i]
            i = 2 + (x[here[0]] != here[1])
            depth += 1
        self.c[counter] += depth
        self.c["depth"] = max(self.c["depth"], depth)
        return parent, edge, here, i

    def __call__(self, x):
        if self.skip:
            self.skip -= 1
            return self.fn(x)
        self.c["probes"] += 1
        _, _, here, i = self.locate(x, "tests")
        old = here[i]
        short = False
        if old is not None:
            if self.prefix:
                self.c["guard_bytes"] += self.prefix
                short = not x.startswith(old.prefix)
            if not short and x == old.key:
                old.used = True
                self.misses = 0
                self.c["equal"] += 1
                return old.answer

        line = Line(x, self.fn(x))
        if self.prefix:
            line.prefix = x[:self.prefix]
            self.c["copies"] += self.prefix
        self.misses = min(self.misses + 1, 3)
        if old is None:
            here[i] = line
        else:
            # A failed equality buys one search for a separating offset.
            for j, (a, b) in enumerate(zip(old.key, x)):
                if a != b:
                    break
            here[i] = [j, a, old, line]
            self.c["short" if short else "failed"] += 1
            self.c["search"] += j + 1
            # A failed eighth-key guard is paid off by the very next key.
            if not short or self.misses == 3:
                self.skip = 7

        victim = admit(self.queue, line, self.c)
        if victim is not None:
            parent, edge, fork, side = self.locate(victim.key, "removal")
            assert fork[side] is victim
            parent[edge] = fork[5 - side]
        return line.answer


class Prefix(Split):
    """Pay for one small stored prefix to detect cheap splits earlier."""
    prefix = WIDTH // 8


class Original:
    """Exact specialization of ChunkMemo for fresh objects sharing one tag."""
    def __init__(self, fn, counts):
        self.fn, self.c = fn, counts
        self.trial = self.kept = None
        self.skip = self.wait = self.misses = 0

    def __call__(self, x):
        self.wait = max(0, self.wait - 1)
        if self.skip:
            self.skip -= 1
            return self.fn(x)
        c = self.c
        c["probes"] += 1
        # All keys have the same length, first, middle and last bytes.
        c["tests"] += 3
        line = self.trial or self.kept
        if line and not self.wait:
            if line.key == x:
                if self.trial:
                    c["evictions"] += self.kept is not None
                    c["promotions"] += 1
                    self.kept, self.trial = line, None
                c["equal"] += 1
                self.misses = 0
                return line.answer
            self.wait = 8
            c["failed"] += 1
        elif line:
            c["blocked"] += 1
        c["evictions"] += self.trial is not None
        c["admissions"] += 1
        self.trial = Line(x, self.fn(x))
        self.misses = min(3, self.misses + 1)
        if self.misses == 3:
            self.skip = 7
        return self.trial.answer


def neighbors():
    return tuple(tuple(j for j in (i - 16, i + 16, i - 1, i + 1)
                       if 0 <= j < WIDTH and
                       (j // 16 == i // 16 or j % 16 == i % 16))
                 for i in range(WIDTH))


def distances(x, adj, counts):
    """Shortest walk from the loading bay to each cell. One means blocked."""
    d = [-1] * WIDTH
    d[0] = 0
    pending = [0]
    edges = 0
    for i in pending:
        edges += len(adj[i])
        for j in adj[i]:
            if d[j] == -1 and not x[j]:
                d[j] = d[i] + 1
                pending.append(j)
    counts["calls"] += 1
    counts["visits"] += len(pending)
    counts["edges"] += edges
    return tuple(d)


def workloads(seed):
    rng = Random(seed)

    def floor():
        # The outside aisles stay clear. Interiors have movable racks.
        return bytes(int(0 < i % 16 < 15 and 0 < i // 16 < 15
                         and rng.random() < 0.22) for i in range(WIDTH))

    def pick(bank, count):
        return [bank[int(len(bank) * rng.random())] for _ in range(count)]

    a, b = [floor() for _ in range(6)], [floor() for _ in range(6)]
    yield "switch", (pick(a, 144) + [floor() for _ in range(96)]
                     + pick(a, 96) + pick(b, 144))
    yield "working", pick([floor() for _ in range(12)], 384)
    yield "scan", [floor() for _ in range(192)]
    # A novel plan on every eighth request can capture every cold probe.
    yield "lock", [a[0]] * 8 + sum(([floor()] + [a[0]] * 7 for _ in range(24)), [])
    # Force long shared prefixes, deep splits, and removal of both fork sides.
    clear = bytes(WIDTH)
    deep = [clear]
    for cell in range(238, 160, -1):
        if 0 < cell % 16 < 15 and len(deep) < 22:
            deep.append(clear[:cell] + b'\1' + clear[cell + 1:])
    yield "deep", [clear] + [x for x in deep[1:] * 2 for _ in range(8)]


def verify_tree(cache):
    assert len(cache.queue) <= CAP
    for line in cache.queue:
        node = cache.root[0]
        while type(node) is list:
            node = node[2 + (line.key[node[0]] != node[1])]
        assert node is line


def run(kind, chunks, adj, frozen=None):
    counts = Counter()

    def solve(x):
        return distances(x, adj, counts)

    if kind == "direct":
        call = solve
    elif kind == "lru":
        call = lru_cache(maxsize=CAP)(solve)
    else:
        call = kind(solve, counts)
    saved = []
    for x in chunks:
        saved.append(call(x))
        if kind in (Split, Prefix):
            verify_tree(call)
    del call
    if kind is Original and frozen is not None:
        check = Counter()
        original = frozen(lambda x: distances(x, adj, check), check)
        assert list(map(original, chunks)) == saved
        for name in ("calls", "visits", "edges", "probes", "failed", "equal",
                     "blocked", "admissions", "promotions"):
            assert check[name] == counts[name]
        assert check["drops"] + check["replaced"] == counts["evictions"]
    return saved, counts


def main(frozen=None):
    adj = neighbors()
    assert sum(map(len, adj)) == 960
    assert distances(bytes(WIDTH), adj, Counter()) == tuple(
        i // 16 + i % 16 for i in range(WIDTH))
    fields = ("calls visits edges probes tests equal failed search removal depth "
              "admissions evictions rotations promotions blocked "
              "short guard_bytes copies").split()
    print("seed case requests method", *fields)
    for seed in (37, 1429):
        for label, raw in workloads(seed):
            assert all(len(x) == WIDTH and x[0] == x[128] == x[-1] == 0 for x in raw)
            expected = None
            for kind in ("direct", Original, Split, Prefix, Full, "lru"):
                # Supply fresh byte objects to every method, including hash caches.
                chunks = [bytes(bytearray(x)) for x in raw]
                saved, counts = run(kind, chunks, adj, frozen)
                del chunks
                if expected is None:
                    expected = saved
                assert saved == expected
                if kind in (Original, Split, Prefix, Full):
                    assert counts["calls"] + counts["equal"] == len(raw)
                if kind in (Split, Prefix):
                    assert counts["failed"] <= (len(raw) + 7) // 8
                    assert counts["depth"] <= CAP
                name = kind if isinstance(kind, str) else kind.__name__
                values = [counts[f] for f in fields]
                if kind == "lru":
                    values[3:] = ["-"] * (len(fields) - 3)
                print(seed, label, len(raw), name, *values)


if __name__ == "__main__":
    main()
