"""Exact ordered warehouse distances. Python 3.10+, no dependencies."""

from collections import Counter, OrderedDict
from random import Random


class Cursor:
    """A deterministic BFS prefix, resumable even partway through a vertex."""

    def __init__(self, n, counts, shared=None):
        self.dist = [-1] * n
        self.queue = [0] * n if shared is None else shared
        self.tail = 0
        counts["init"] += n * (2 if shared is None else 1)
        counts["builders"] += 1

    def start(self, source, counts):
        counts["starts"] += 1
        counts["resets"] += self.tail
        for i in range(self.tail):
            self.dist[self.queue[i]] = -1
        self.dist[source] = 0
        self.queue[0] = source
        self.tail = 1
        self.head = self.edge = 0
        counts["discoveries"] += 1

    def extend(self, graph, target, counts):
        d, q = self.dist, self.queue
        if target is not None and d[target] >= 0:
            return
        while self.head < self.tail < len(graph):
            u = q[self.head]
            neighbors = graph[u]
            counts["row_reads"] += 1
            while self.edge < len(neighbors):
                v = neighbors[self.edge]
                self.edge += 1
                counts["edges"] += 1
                if d[v] < 0:
                    d[v] = d[u] + 1
                    q[self.tail] = v
                    self.tail += 1
                    counts["discoveries"] += 1
                    if v == target or self.tail == len(graph):
                        return
            self.head += 1
            self.edge = 0


class Watch:
    """Two FIFO slots per bucket. Return a hit, victim and insertion slot."""

    def __init__(self, counts):
        self.a = [(-1, None)] * 8
        self.b = [(-1, None)] * 8
        self.credit = 4
        self.anchor = None
        counts["setup_keys"] += 16

    def locate(self, key, counts):
        counts["gates"] += 1
        if self.credit < 0:
            counts["watches"] += 1
            if self.anchor[0] == key:
                self.credit = 0
                return self.anchor[1], None, None
            self.credit += 1
            return None, None, None
        i = key & 7
        counts["probes"] += 1
        counts["slot_reads"] += 1
        pair = self.a[i]
        if pair[0] != key:
            pair = self.b[i]
            counts["slot_reads"] += 1
            if pair[0] != key:
                self.credit = self.credit - 1 if self.credit else -16
                return None, pair[1], i
        self.credit = min(4, self.credit + 1)
        return pair[1], None, None

    def save(self, key, value, slot, counts):
        self.b[slot] = self.a[slot]
        self.anchor = self.a[slot] = (key, value)
        counts["moves"] += 1


class LRU:
    def __init__(self, capacity):
        self.limit = capacity
        self.rows = OrderedDict()

    def locate(self, key, counts):
        counts["probes"] += 1
        value = self.rows.get(key)
        if value is not None:
            self.rows.move_to_end(key)
            counts["moves"] += 1
            return value, None, None
        victim = None
        if len(self.rows) == self.limit:
            _, victim = self.rows.popitem(last=False)
        return None, victim, key

    def save(self, key, value, slot, counts):
        self.rows[slot] = value


def solve(graph, requests, mode):
    """Process directed unweighted source/target queries in arrival order."""
    if mode not in MODES:
        raise ValueError(mode)
    c = Counter()
    lazy = mode in ("direct", "resume-watch", "resume-lru", "resume-8")
    if mode == "direct":
        cache = None
    elif mode in ("watch", "resume-watch"):
        cache = Watch(c)
    else:
        cache = LRU(8 if mode == "resume-8" else 16)
    n = len(graph)
    shared = None if lazy else [0] * n
    c["init"] += 0 if lazy else n
    scratch = None
    replies = []
    for ticket, (source, target) in enumerate(requests):
        if cache is None:
            value, victim, slot = None, None, None
        else:
            value, victim, slot = cache.locate(source, c)
        if value is None:
            if victim is not None:
                c["evicts"] += 1
            if not lazy:
                state = Cursor(n, c, shared)
                state.start(source, c)
                state.extend(graph, None, c)
                value = state.dist
            else:
                if slot is None:
                    if scratch is None:
                        scratch = Cursor(n, c)
                    value = scratch
                else:
                    value = victim if victim is not None else Cursor(n, c)
                value.start(source, c)
            if slot is not None:
                cache.save(source, value, slot, c)
                c["inserts"] += 1
        if lazy:
            value.extend(graph, target, c)
            distance = value.dist[target]
        else:
            distance = value[target]
        replies.append((ticket, source, target, distance))
    return replies, c


def oracle(graph, requests):
    """Independent layer expansion, using every neighbor of each current layer."""
    rows = {}
    answers = []
    for ticket, (s, t) in enumerate(requests):
        if s not in rows:
            distances = {s: 0}
            layer = {s}
            depth = 0
            while layer:
                depth += 1
                layer = {v for u in layer for v in graph[u] if v not in distances}
                distances.update(dict.fromkeys(layer, depth))
            rows[s] = distances
        answers.append((ticket, s, t, rows[s].get(t, -1)))
    return answers


def samples(seed):
    draw = Random(seed).random
    aisles = [[] for _ in range(256)]
    for v in range(256):
        if v % 16:
            aisles[v].append(v - 1)
            aisles[v - 1].append(v)
        if v >= 16 and (v % 16 in (0, 7, 15) or draw() < 0.16):
            aisles[v].append(v - 16)
            aisles[v - 16].append(v)
    graph = tuple(map(tuple, aisles))
    ids = sorted(range(256), key=lambda _: draw())

    def trip(s):
        return s, (s + 1 + int(255 * draw())) % 256

    switches = []
    for i in range(0, 216, 36):
        switches.extend(trip(ids[i + int(4 * draw())]) for _ in range(32))
        switches.extend((s, graph[s][0]) for s in ids[i + 4:i + 36])
    yield graph, "switch", switches
    yield graph, "near", [(s, graph[s][0]) for s in ids]
    yield graph, "cycle", [trip(s) for s in ids[:17] * 12]
    blind = list(map(trip, ids[4:8]))
    for s in ids[8:20]:
        blind.append(trip(s))
        blind.extend(trip(k) for k in ids[:4] * 4)
    yield graph, "blind", blind


MODES = ("direct", "lru", "watch", "resume-watch", "resume-lru", "resume-8")
FIELDS = ("starts", "edges", "row_reads", "discoveries", "init", "resets", "builders",
          "setup_keys", "gates", "probes", "slot_reads", "watches", "moves", "inserts", "evicts")


def check(graph, requests):
    expected = oracle(graph, requests)
    saved = {}
    for mode in MODES:
        answers, counts = solve(graph, requests, mode)
        assert answers == expected, mode
        saved[mode] = answers, counts
    for answers, counts in saved.values():
        assert answers == expected
    for mode in ("resume-watch", "resume-lru", "resume-8"):
        assert saved[mode][1]["edges"] <= saved["direct"][1]["edges"]
    for full, lazy in (("watch", "resume-watch"), ("lru", "resume-lru")):
        for field in ("starts",) + FIELDS[7:]:
            assert saved[full][1][field] == saved[lazy][1][field]
        assert saved[lazy][1]["edges"] <= saved[full][1]["edges"]
    return saved


def main():
    check(((),), [])
    # Every directed graph on three vertices without self loops.
    arcs = [(u, v) for u in range(3) for v in range(3) if u != v]
    for mask in range(64):
        tiny = [[] for _ in range(3)]
        for bit, (u, v) in enumerate(arcs):
            if mask & (1 << bit):
                tiny[u].append(v)
        check(tiny, [(s, t) for t in (1, 2, 0, 2) for s in range(3)])
    graph = ((1, 2), (3,), (0,), (), (4,))
    check(graph, [(s, t) for s in range(5) for t in (2, 4, 1, 0, 3, 2)] * 3)
    print("seed trace requests mode", *FIELDS)
    for seed in (11, 29):
        for graph, label, requests in samples(seed):
            for mode, (_, counts) in check(graph, requests).items():
                print(seed, label, len(requests), mode, *(counts[k] for k in FIELDS))


if __name__ == "__main__":
    main()
