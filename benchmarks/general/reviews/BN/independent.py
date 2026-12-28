"""Standalone comparison of exact reuse strategies for ordered page scans."""

from collections import OrderedDict
from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass(frozen=True, slots=True, eq=False)
class Page:
    words: bytes  # Identity keys. No hashing or equality scan of the payload.

    def __len__(self):
        return len(self.words)


def layout(width, used, page):
    """Greedy word layout. Output starting columns, with 255 for a hard break."""
    row = bytearray()
    for length in page.words:
        if not length:
            row.append(255)
            used = 0
        else:
            col = used + (used != 0)
            if col + length > width:
                col = 0
            row.append(col)
            used = col + length
    return used, bytes(row)


@dataclass
class Counts:
    calls: int = 0
    words: int = 0
    rows: int = 0
    anchors: int = 0
    probes: int = 0
    states: int = 0
    marks: int = 0
    gets: int = 0
    evicts: int = 0
    clears: int = 0
    peak: int = 0
    reads: int = 0
    writes: int = 0
    roots: int = 0

    def compute(self, step, option, state, page):
        self.calls += 1
        self.words += len(page)
        return step(option, state, page)


class Direct:
    def __init__(self):
        self.c = Counts()

    def run(self, step, option, state, pages):
        rows = []
        for page in pages:
            state, row = self.c.compute(step, option, state, page)
            rows.append(row)
        self.c.rows += len(rows)
        return state, tuple(rows)


class Cached(Direct):
    last = None

    def run(self, step, option, start, pages):
        old = self.last
        if old and (old[0] is not step or old[1] != option):
            self.clear()
            self.last = old = None
        if old and old[3] is pages and old[2] == start:
            self.c.roots += 1
            return old[4]
        reply = self.scan(step, option, start, pages)
        self.c.rows += len(pages)
        self.last = step, option, start, pages, reply
        return reply


class Ends(Cached):
    """Previous snapshot, same index or same distance from the end."""

    def clear(self):
        self.boundary = None

    def scan(self, step, option, state, pages):
        c, rows, marks = self.c, [], [state]
        old = self.last[3] if self.last else ()
        delta, bias, search = len(old) - len(pages), 0, False
        if old and pages:
            c.anchors += 1
            search = old[0] is pages[0]
            if not search:
                c.anchors += 1
                search = old[-1] is pages[-1]
                bias = delta

        def match(j, page, state):
            c.probes += 1
            if 0 <= j < len(old) and old[j] is page:
                c.states += 1
                return self.boundary[j] == state
            return False

        for i, page in enumerate(pages):
            j = i + bias
            hit = search and match(j, page, state)
            if search and not hit and delta:
                j = i + delta - bias
                if match(j, page, state):
                    bias, hit = delta - bias, True
            if hit:
                state, row = self.boundary[j + 1], self.last[4][1][j]
            else:
                state, row = c.compute(step, option, state, page)
            rows.append(row)
            marks.append(state)
        c.marks += len(marks)
        self.boundary = marks
        return state, tuple(rows)


class LRU(Cached):
    """Store values directly in a recency-ordered map."""

    def __init__(self, capacity):
        super().__init__()
        self.capacity = capacity
        self.table = OrderedDict()

    def clear(self):
        self.c.clears += len(self.table)
        self.table.clear()

    def scan(self, step, option, state, pages):
        c, table, rows = self.c, self.table, []
        for page in pages:
            key = page, state
            c.gets += 1
            value = table.get(key)
            if value is None:
                value = c.compute(step, option, state, page)
                if len(table) == self.capacity:
                    table.popitem(last=False)
                    c.evicts += 1
                table[key] = value
                c.peak = max(c.peak, len(table))
            else:
                table.move_to_end(key)
            state, row = value
            rows.append(row)
        return state, tuple(rows)


class Memo(Cached):
    """A fixed FIFO ring. Optionally try the previous slot's last successor."""

    def __init__(self, hints=False, capacity=64):
        super().__init__()
        if capacity < 1:
            raise ValueError("positive capacity required")
        self.hints, self.capacity = hints, capacity
        self.index, self.ring, self.links = {}, [], []
        self.victim = 0

    def clear(self):
        self.c.clears += len(self.ring)
        self.index.clear()
        self.ring.clear()
        self.links.clear()
        self.victim = 0

    def scan(self, step, option, state, pages):
        c, ring, links = self.c, self.ring, self.links
        rows = []
        prev = -1
        for page in pages:
            slot = guess = -1
            if self.hints and prev >= 0:
                c.reads += 1
                guess = links[prev]
                if guess >= 0:
                    c.probes += 1
                    candidate = ring[guess][0]
                    if candidate[0] is page:
                        c.states += 1
                        if candidate[1] == state:
                            slot = guess
            if slot < 0:
                key = page, state
                c.gets += 1
                slot = self.index.get(key, -1)
                if slot < 0:
                    value = c.compute(step, option, state, page)
                    slot = self.victim
                    self.victim = (slot + 1) % self.capacity
                    if slot < len(ring):
                        del self.index[ring[slot][0]]
                        c.evicts += 1
                        ring[slot] = key, value
                        if self.hints:
                            links[slot] = -1
                        if prev == slot:
                            prev = -1  # The predecessor was just evicted.
                    else:
                        ring.append((key, value))
                        c.peak = max(c.peak, len(ring))
                        if self.hints:
                            links.append(-1)
                    self.index[key] = slot
                    c.writes += int(self.hints)
            if self.hints and prev >= 0 and guess != slot:
                links[prev] = slot
                c.writes += 1
            state, row = ring[slot][1]
            prev = slot
            rows.append(row)
        return state, tuple(rows)


def cases(seed):
    rng = Random(seed)

    def fresh(hard=False):
        widths = bytes(rng.randrange(1, 13) for _ in range(47))
        return Page(widths + bytes([0 if hard else rng.randrange(1, 13)]))

    def jobs(versions):
        return [(layout, 60, 0, p) for p in versions]

    # Insert new material, duplicate an existing page, then remove one.
    p = tuple(fresh(i % 8 == 7) for i in range(48))
    versions = [p]
    for i in range(7):
        k = rng.randrange(len(p))
        if i % 3 == 2:
            p = p[:k] + p[k + 1:]
        else:
            extra = fresh() if i % 3 == 0 else rng.choice(p)
            p = p[:k] + (extra,) + p[k:]
        versions.append(p)
    yield "splice", jobs(versions)

    for hard in (True, False):
        sections = [tuple(fresh(hard and i == 7) for i in range(8))
                    for _ in range(6)]
        versions = []
        for _ in range(8):
            rng.shuffle(sections)
            versions.append(tuple(page for group in sections for page in group))
        yield "sections" if hard else "flow", jobs(versions)

    p = tuple(fresh(True) for _ in range(48))
    yield "reverse", jobs([p, p[::-1]] * 4)
    prefix = tuple(fresh() for _ in range(64))
    yield "overflow", jobs([prefix + (fresh(),) for _ in range(8)])


def literal(width, start, pages):
    """Independent check using actual strings for the partly filled line."""
    line = "x" * start
    rows = []
    for page in pages:
        row = []
        for length in page.words:
            if length:
                word = "x" * length
                trial = line + " " + word if line else word
                line = trial if len(trial) <= width else word
                row.append(len(line) - length)
            else:
                line = ""
                row.append(255)
        rows.append(bytes(row))
    return len(line), tuple(rows)


def compare(jobs, cap=64):
    engines = (Direct(), Ends(), LRU(cap), Memo(False, cap), Memo(True, cap))
    saved = []
    for job in jobs:
        replies = tuple(engine.run(*job) for engine in engines)
        if job[0] is layout and replies[0] != literal(*job[1:]):
            raise AssertionError("layout differs from literal lines")
        if any(reply != replies[0] for reply in replies[1:]):
            raise AssertionError("different full replies")
        saved.append(replies)
    counts = tuple(engine.c for engine in engines)
    del engines
    for replies in saved:
        if any(reply != replies[0] for reply in replies[1:]):
            raise AssertionError("saved reply changed")
    plain, hint = counts[-2:]
    if (plain.calls, plain.evicts, plain.clears) != (hint.calls, hint.evicts, hint.clears):
        raise AssertionError("hints changed FIFO policy")
    return counts


def alternate(width, used, page):
    return layout(width, used, Page(page.words[::-1]))


def verify():
    a, b, reset = (Page(bytes([x])) for x in (2, 3, 0))
    # At width 5 these two words cannot share a line. Last width matters.
    if layout(5, 0, Page(bytes([2, 3, 0, 1]))) != (1, bytes([0, 0, 255, 0])):
        raise AssertionError("wrong line breaks")
    small = [(layout, 5, s, p) for n in range(4)
             for p in product((a, b, reset), repeat=n) for s in (0, 1)]
    for first in small:
        for second in small:
            compare((first, second), 2)
    p = (a, b, reset, a, a, b, Page(bytes([2, 1])), Page(b''))
    q = tuple(Page(x.words) for x in p)
    jobs = [(layout, 5, 0, x) for x in (p, p, q, p[::-1], p)]
    jobs += [(layout, 5, 2, p), (layout, 6, 2, p), (alternate, 6, 2, p)]
    for cap in (1, 2, 3, 64):
        counts = compare(jobs, cap)
        if any(c.roots != 1 for c in counts[1:]):
            raise AssertionError("incorrect root invalidation")
    print(len(small)**2, "ordered job pairs plus capacity and version checks passed")


def main():
    verify()
    print("seed workload pages method", *vars(Counts()))
    for seed in (137, 827):
        for label, jobs in cases(seed):
            unique = len({page for *_, pages in jobs for page in pages})
            for name, c in zip(("direct", "ends", "lru", "fifo", "hint"), compare(jobs)):
                print(seed, label, unique, name, *vars(c).values())
            if label == "overflow":
                for k in (65, 72):
                    _, _, lru, fifo, hint = compare(jobs, k)
                    print("capacity", k, "lru/fifo calls", lru.calls, fifo.calls,
                          "hint gets", hint.gets)


if __name__ == "__main__":
    main()
