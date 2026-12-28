"""Compare incremental per-start orbits with sharing of completed routes."""

from dataclasses import dataclass
from itertools import product, repeat
from random import Random


@dataclass
class Work:
    calls: int = 0           # step calls / edge-cache insertions
    labels: int = 0          # label bytes held by the edge cache
    roots: int = 0           # lookups by initial state
    traces: int = 0
    rows: int = 0            # trace appends and edge-cache probes
    tape: int = 0            # bytes appended to traces
    probes: int = 0          # lookups in a trace's cycle detector
    released: int = 0        # detector entries discarded on closure
    homes: int = 0           # lookups in the shared directory
    publishes: int = 0       # insertion attempts in the directory
    routes: int = 0          # suffix summaries installed
    spans: int = 0           # contiguous trace intervals consumed
    skips: int = 0           # whole attached routes consumed
    events: int = 0          # nonempty attached fragments visited
    cycles: int = 0          # residual cycle calculations
    keys: int = 0            # exact byte-period lookups
    key_bytes: int = 0       # bytes copied to form period keys
    periods: int = 0         # distinct byte periods
    kept: int = 0            # distinct byte-period payload
    builds: int = 0          # repeat block builds or replacements
    built: int = 0           # bytes written into repeat blocks
    live: int = 0            # retained repeat block bytes
    parts: int = 0
    joined: int = 0
    output: int = 0


class _Trace:
    def __init__(self, start):
        self.nodes = [start]
        self.totals = [0]
        self.off = [0]
        self.buf = bytearray()
        self.seen = {}
        self.cut = self.next = self.route = None
        self.period = None

    def attach(self, other, at):
        # Enter a previously closed trace. Its chain ends at a cyclic trace.
        self.next = other, at
        if other.cut is not None:
            self.route = 0, 0, None, other, at
            return
        steps, gain, events, terminal, pos = other.route
        steps += len(other.nodes) - 1 - at
        gain += other.totals[-1] - other.totals[at]
        if other.off[at] < other.off[-1]:
            events = memoryview(other.buf)[other.off[at]:], events
        self.route = steps, gain, events, terminal, pos

    def turns(self, count, parts, w, pool):
        left = self.off[self.cut]
        width = len(self.buf) - left
        if not width or not count:
            return
        # Both algorithms intern identical output periods across all starts.
        if self.period is None:
            data = bytes(memoryview(self.buf)[left:])
            w.keys += 1
            w.key_bytes += width
            self.period = pool.get(data)
            if self.period is None:
                self.period = pool[data] = [data, data, 1]
                w.periods += 1
                w.kept += width
        data, block, scale = self.period
        cap = max(1, 2048 // width)
        if scale < min(count, cap):
            if scale > 1:
                w.live -= len(block)
            scale = min(cap, max(count, 2 * scale))
            block = data * scale
            self.period[1:] = block, scale
            w.live += len(block)
            w.built += len(block)
            w.builds += 1
        copies, rest = divmod(count, scale)
        parts.extend(repeat(block, copies))
        if rest:
            parts.append(memoryview(block)[:rest * width])


class Paths:
    """Pure step(state) -> (next, signed gain, bytes), finite integer states."""

    def __init__(self, step, share=True):
        self.step = step
        self.share = share
        self.edges = {}
        self.roots = {}
        self.home = {}
        self.pool = {}
        self.work = Work()

    def _extend(self, t, end):
        w = self.work
        while len(t.nodes) <= end:
            s = t.nodes[-1]
            if self.share:
                w.homes += 1
                known = self.home.get(s)
                if known is not None:
                    t.attach(*known)
                    w.routes += 1
                    break
            w.probes += 1
            t.cut = t.seen.get(s)
            if t.cut is not None:
                break
            t.seen[s] = len(t.nodes) - 1
            edge = self.edges.get(s)
            if edge is None:
                edge = self.edges[s] = self.step(s)
                w.calls += 1
                w.labels += len(edge[2])
            state, gain, label = edge
            t.nodes.append(state)
            t.totals.append(t.totals[-1] + gain)
            t.buf.extend(label)
            t.off.append(len(t.buf))
            w.rows += 1
            w.tape += len(label)
        else:
            return
        if self.share:
            for state, pos in t.seen.items():
                self.home.setdefault(state, (t, pos))
            w.publishes += len(t.seen)
        w.released += len(t.seen)
        t.seen = None

    def run(self, start, length, total=0):
        if not length:
            return start, total, b""
        w = self.work
        known = None
        if self.share:
            w.homes += 1
            known = self.home.get(start)
        if known is not None:
            t, at = known
        else:
            at = 0
            w.roots += 1
            t = self.roots.get(start)
            if t is None:
                t = self.roots[start] = _Trace(start)
                w.traces += 1
            if t.seen is not None:
                self._extend(t, length)

        parts = []
        while True:
            w.spans += 1
            end = min(at + length, len(t.nodes) - 1)
            total += t.totals[end] - t.totals[at]
            if t.off[at] != t.off[end]:
                parts.append(memoryview(t.buf)[t.off[at]:t.off[end]])
            length -= end - at
            if not length:
                break
            if t.cut is not None:
                w.cycles += 1
                i = t.cut
                q, r = divmod(length, end - i)
                end = i + r
                total += q * (t.totals[-1] - t.totals[i]) + t.totals[end] - t.totals[i]
                t.turns(q, parts, w, self.pool)
                if t.off[i] != t.off[end]:
                    parts.append(memoryview(t.buf)[t.off[i]:t.off[end]])
                break

            steps, gain, events, last, pos = t.route
            if steps and length >= steps:
                w.skips += 1
                total += gain
                length -= steps
                while events:
                    chunk, events = events
                    parts.append(chunk)
                    w.events += 1
                t, at = last, pos
            else:
                t, at = t.next
        data = b"".join(parts)
        w.parts += len(parts)
        w.joined += len(data)
        w.output += len(data)
        return t.nodes[end], total, data


def direct(step, s, n, base):
    data = bytearray()
    for _ in range(n):
        s, gain, label = step(s)
        base += gain
        data.extend(label)
    return s, base, bytes(data)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    levels = [draw(256) for _ in range(13)]

    def display(s):
        phase, old = divmod(s, 256)
        value = (3 * old + levels[phase] + 2) // 4
        change = bytes((phase, value)) if value // 32 != old // 32 else b""
        return (phase + 1) % 13 * 256 + value, value, change

    starts = [(i % 13) * 256 + (37 * i + seed) % 256 for i in range(96)]
    for label, users in (("one", starts[:1]), ("many", starts)):
        requests = [(users[0], 30000 + draw(1000), -7)]
        for round_id in range(64 if label == "one" else 3):
            for s in users:
                n = draw(8) if round_id == 0 else 60 + draw(1400)
                requests.append((s, n, draw(40001) - 20000))
        yield label, 3328, display, requests

    def chain(s):
        return max(0, s - 1), (s % 7) - 3, bytes((s,)) if s and s % 73 == 0 else b""

    # Publish one edge at a time, then stop halfway up the attached path.
    requests = [(s, 1536 + draw(100), s) for s in range(192)]
    requests += [(191 - draw(16), 55 + draw(64), -j) for j in range(320)]
    yield "chain", 192, chain, requests

    def ring(s):
        return (s + 1) % 127, s - 63, bytes((s,)) if s % 11 == 0 else b""

    yield "open", 127, ring, [(s, 121 + draw(6), seed) for s in range(127)]


def verify(result, expected):
    if (type(result) is not tuple or tuple(map(type, result)) != (int, int, bytes)
            or result != expected):
        raise AssertionError("incorrect state, total, ordered bytes or result type")


def _case(step, size, requests, previous, report):
    engines = [Paths(step, False), Paths(step)]
    if previous is not None:
        engines.append(previous(size, step))
    saved = []
    delivered = 0
    for j, query in enumerate(requests):
        expected = direct(step, *query)
        delivered += len(expected[2])
        for obj in engines:
            actual = obj.run(*query)
            verify(actual, expected)
            if j % 29 == 0 or len(requests) < 40:
                saved.append((actual, expected))
    if report:
        print(len(requests), "requests", sum(q[1] for q in requests), "actions",
              delivered, "bytes")
        for kind, obj in zip(("private", "shared", "original"), engines):
            print(kind, obj.work)
    for actual, expected in saved:
        verify(actual, expected)
    del obj, engines
    for actual, expected in saved:
        verify(actual, expected)


def check(previous=None):
    for seed in (37, 83):
        for name, size, step, requests in cases(seed):
            print(seed, name, end=" ")
            _case(step, size, requests, previous, True)
    count = 0
    for size in range(1, 5):
        for mapping in product(range(size), repeat=size):
            edges = [(v, 2 * i - 3, bytes((i, 0)) if i % 2 else b"")
                     for i, v in enumerate(mapping)]
            requests = [(s, n, 13 - n) for n in (0, 1, 2, 40, 5, 4, 3, 1, 123)
                        for s in reversed(range(size))]
            _case(edges.__getitem__, size, requests, previous, False)
            count += len(requests)
    print("ok", count, "additional small graph queries")


if __name__ == "__main__":
    check()
