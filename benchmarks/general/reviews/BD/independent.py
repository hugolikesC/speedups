"""Ordered timetable edits. Compare replay, global guards and two page caches."""

from dataclasses import dataclass
from random import Random


@dataclass
class Work:
    reads: int = 0
    emits: int = 0
    join: int = 0
    probes: int = 0
    equal: int = 0
    writes: int = 0
    retire: int = 0
    links: int = 0
    shifts: int = 0
    hits: int = 0


def travel(station, row):
    # A deterministic step. None means no emitted record.
    return (row[1], row) if row[0] == station else (station, None)


def replay(pages, w, tape=None):
    station = 1
    answer = []
    base = 0
    w.probes += len(pages)
    for page in pages:
        for i, row in enumerate(page, 1):
            if row[0] == station:
                if tape is not None:
                    tape.append((base + i, station))
                station = row[1]
                answer.append(row)
        base += len(page)
    w.reads += base
    w.emits += len(answer)
    if tape is not None:
        tape.append((base + 1, station))
        w.writes += len(tape)
    return tuple(answer)


class Global:
    """Specialize the original forward query and sparse shifts to travel."""

    def __init__(self, pages, w):
        self.tape, self.shift = [], {}
        self.losses = self.wait = 0
        self.result = replay(pages, w, self.tape)

    def safe(self, p, d, added, w):
        m = len(self.tape)
        i = drift = 0
        step = 1 << (m.bit_length() - 1)
        while step:
            j = i + step
            if j <= m:
                w.probes += 1
                off = drift + self.shift.get(j, 0)
                end = self.tape[j - 1][0] + off
                if end <= p:
                    i, drift = j, off
                else:
                    limit = end
            step >>= 1
        if p + d >= limit:
            return False
        w.probes += 1
        need = self.tape[i][1]
        for row in added:
            w.reads += 1
            if row[0] == need:
                return False
        delta = len(added) - d
        if delta:
            j = i + 1
            while j <= m:
                w.probes += 1
                w.writes += 1
                prev = self.shift.get(j)
                w.retire += int(prev is not None)
                self.shift[j] = (prev or 0) + delta
                j += j & -j
        return True

    def update(self, pages, edit, w):
        b, p, d, added = edit
        if self.tape is not None:
            w.probes += b
            pos = p + sum(len(pages[i]) for i in range(b))
            if self.safe(pos, d, added, w):
                self.losses = 0
                w.hits += 1
                return self.result
            w.retire += len(self.tape) + len(self.shift)
            self.tape, self.shift = None, {}
            self.losses += 1
            if self.losses == 2:
                self.wait, self.losses = 6, 0
        if self.wait:
            self.wait -= 1
        else:
            self.tape = []
        self.result = replay(pages, w, self.tape)
        return self.result

    def size(self):
        return len(self.tape or ()) + len(self.shift)


def same(left, right, w):
    if len(left) != len(right):
        return False
    for a, b in zip(left, right):
        w.equal += 1
        if a != b:
            return False
    return True


@dataclass
class Run:
    start: int
    end: int
    output: tuple
    states: list | None

    def size(self):
        return 1 + (len(self.states) if self.states is not None else 0)


class Pages:
    """Two most recent entry states per page. Optionally certify an edit locally."""

    def __init__(self, pages, w, certify=False, step=travel, initial=1):
        self.step = step
        self.certify = certify
        self.active = []
        self.spare = [None] * len(pages)
        w.links += 2 * len(pages)
        state = initial
        for page in pages:
            w.probes += 1
            run = self.scan(page, 0, len(page), state, certify, w)
            self.active.append(run)
            state = run.end
        self.result = self.pack(w)

    def scan(self, rows, p, n, state, record, w):
        start = state
        states = [state] if record else None
        out = []
        for i in range(p, p + n):
            state, event = self.step(state, rows[i])
            if event is not None:
                out.append(event)
            if record:
                states.append(state)
        w.reads += n
        w.emits += len(out)
        w.writes += 1 + (n + 1 if record else 0)
        return Run(start, state, tuple(out), states)

    def pack(self, w):
        w.probes += len(self.active)
        result = tuple(event for run in self.active for event in run.output)
        w.join += len(result)
        return result

    def patch(self, page, run, p, d, added, w):
        # Called before the physical edit. Compare exact local transitions.
        w.probes += 1
        state = run.states[p]
        if d == len(added) == 1:
            # Equal point transitions leave every saved cut intact.
            x, a = self.step(state, page[p])
            y, b = self.step(state, added[0])
            w.reads += 2
            w.emits += (a is not None) + (b is not None)
            agree = x == y
            w.equal += 1 + agree
            return agree and a == b
        old = self.scan(page, p, d, state, False, w)
        new = self.scan(added, 0, len(added), state, True, w)
        w.retire += old.size() + new.size()
        w.equal += 1
        if old.end != new.end or not same(old.output, new.output, w):
            return False
        if d != len(added):
            w.shifts += len(run.states) - (p + d + 1)
        w.writes += len(added) + 1
        w.retire += d + 1
        run.states[p:p + d + 1] = new.states
        return True

    def update(self, pages, edit, w):
        b, p, d, added = edit
        page = pages[b]
        w.probes += 1
        old = self.active[b]
        if self.spare[b] is not None:
            w.retire += self.spare[b].size()
            self.spare[b] = None
            w.links += 1
        hit = (self.certify and d + len(added) < len(page)
               and self.patch(page, old, p, d, added, w))
        page[p:p + d] = added
        if hit:
            w.hits += 1
            return self.result

        cur = self.scan(page, 0, len(page), old.start, self.certify, w)
        self.active[b] = cur
        w.links += 1
        w.retire += old.size()
        w.equal += 1
        if cur.end == old.end and same(old.output, cur.output, w):
            w.hits += 1
            return self.result

        for i in range(b + 1, len(pages)):
            w.probes += 1
            front, back = self.active[i], self.spare[i]
            w.equal += 1
            if front.start == cur.end:
                break
            if back is not None:
                w.equal += 1
            if back is not None and back.start == cur.end:
                cur = back
            else:
                if back is not None:
                    w.retire += back.size()
                cur = self.scan(pages[i], 0, len(pages[i]), cur.end, self.certify, w)
            self.active[i], self.spare[i] = cur, front
            w.links += 2
        self.result = self.pack(w)
        return self.result

    def size(self):
        return sum(r.size() for cache in (self.active, self.spare)
                   for r in cache if r is not None)

    def fragments(self):
        return sum(len(r.output) for cache in (self.active, self.spare)
                   for r in cache if r is not None)


def timetable(seed, stations):
    rng = Random(seed)

    def trip():
        return (1 << rng.randrange(stations), 1 << rng.randrange(stations),
                rng.randrange(5))

    start = [[trip() for _ in range(64)] for _ in range(24)]
    for page in start:
        page[20:22] = page[18:20]
    pages = [page[:] for page in start]
    edits = []
    for _ in range(120):
        b = rng.randrange(len(pages))
        page = pages[b]
        p = rng.randrange(len(page))
        action = rng.randrange(6)
        if action == 0:
            d, added = 0, (trip(),)
        elif action == 1:
            d, added = 1, ()
        elif action == 2:
            d = min(4, len(page) - p)
            added = tuple(reversed(page[p:p + d]))
        elif action == 3:
            d, added = 1, (page[p],)
        elif action == 4:
            origin, dest, code = page[p]
            d, added = 1, ((origin, dest, code + 1),)
        else:
            d, added = min(2, len(page) - p), (trip(), trip(), trip())
        edits.append((b, p, d, added))
        page[p:p + d] = added
    return start, edits


def lanes(alternate):
    pages = [[(2, 2, 0), (4, 4, 0)] * 32 for _ in range(24)]
    pages[0][0] = (1, 2, 0)
    edits = []
    for i in range(36):
        dest = 4 if alternate and i % 2 == 0 else 2
        edits.append((0, 0, 1, ((1, dest, i + 1),)))
    return pages, edits


def compare(name, initial, edits):
    cold = [Work() for _ in range(4)]
    work = [Work() for _ in range(4)]
    rows, blocks, local = ([pg[:] for pg in initial] for _ in range(3))
    whole = Global(rows, cold[1])
    cached = Pages(blocks, cold[2])
    patch = Pages(local, cold[3], True)
    answer = replay(rows, cold[0])
    assert answer == whole.result == cached.result == patch.result
    saved = [(answer, whole.result, cached.result, patch.result)]
    cuts = inserts = moves = 0
    peak = [0, whole.size(), cached.size(), patch.size()]
    for edit in edits:
        b, p, d, added = edit
        assert 0 <= p <= p + d <= len(rows[b])
        cuts += d
        inserts += len(added)
        if d != len(added):
            moves += len(rows[b]) - p - d
        rows[b][p:p + d] = added
        want = replay(rows, work[0])
        g = whole.update(rows, edit, work[1])
        c = cached.update(blocks, edit, work[2])
        t = patch.update(local, edit, work[3])
        assert g == c == t == want
        saved.append((want, g, c, t))
        for i, engine in enumerate((whole, cached, patch), 1):
            assert engine.size() == cold[i].writes + work[i].writes - work[i].retire
            peak[i] = max(peak[i], engine.size())
    assert rows == blocks == local
    print(name, "edits/cut/insert/moved", len(edits), cuts, inserts, moves)
    print("  setup direct", cold[0])
    print("  setup global", cold[1])
    print("  setup pages", cold[2])
    print("  setup patch", cold[3])
    for i, label in enumerate(("direct", "global", "pages", "patch")):
        print(" ", label, work[i], "peak", peak[i])
    print("  final page output references", cached.fragments(), patch.fragments())
    del engine, whole, cached, patch
    assert all(a == b == c == d for a, b, c, d in saved)


def check_order():
    # A different transition. A silent edit can alter a later visible value.
    def arithmetic(x, row):
        op, v = row
        if op == "+":
            return x + v, None
        if op == "*":
            return x * v, None
        return x, x

    plus, twice, show = ("+", 1), ("*", 2), ("?", 0)
    pages = [[plus, plus, twice, show, show], [], [show]]
    w = Work()
    cache = Pages(pages, w, True, arithmetic, 0)
    first = cache.result
    assert first == (4, 4, 4)
    assert cache.update(pages, (0, 1, 2, (twice, plus)), w) == (3, 3, 3)
    assert cache.update(pages, (1, 0, 0, (plus,)), w) == (3, 3, 4)
    assert cache.update(pages, (1, 0, 1, ()), w) == (3, 3, 3)
    assert first == (4, 4, 4)

    # Equal exit and output, but internal boundaries need refreshing.
    pages = [[plus, ("+", 2), show, show, show, show]]
    cache = Pages(pages, w, True, arithmetic, 0)
    cache.update(pages, (0, 0, 2, (("+", 2), plus)), w)
    assert cache.active[0].states[1] == 2
    assert cache.update(pages, (0, 1, 0, (show,)), w) == (2, 3, 3, 3, 3)

    # A hidden change for the active station can affect the spare route.
    a, b = (1, 2, 0), (1, 4, 0)
    left, right = (2, 2, 1), (4, 4, 1)
    changed = (2, 2, 9)
    pages = [[a], [left, right, right]]
    cache = Pages(pages, w, True)
    assert cache.update(pages, (0, 0, 1, (b,)), w) == (b, right, right)
    assert cache.update(pages, (1, 0, 1, (changed,)), w) == (b, right, right)
    assert cache.update(pages, (0, 0, 1, (a,)), w) == (a, changed)


if __name__ == "__main__":
    check_order()
    for count in (16, 3):
        for seed in (17, 43):
            compare(f"{count} stations seed {seed}", *timetable(seed, count))
    compare("alternating", *lanes(True))
    compare("hot code", *lanes(False))
    print("Full ordered replies and retained replies passed.")
