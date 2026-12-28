"""Event-driven pure pipelines. Run this file for deterministic work counts."""

from dataclasses import dataclass


_ANY = (None, None)
MODES = ("direct", "index", "edge", "gate", "auto")


@dataclass
class Work:
    edits: int = 0
    writes: int = 0
    probes: int = 0
    hits: int = 0
    avoided: int = 0
    visits: int = 0
    tests: int = 0
    dirty: int = 0
    roots: int = 0
    reads: int = 0
    meets: int = 0
    links: int = 0
    unlinks: int = 0
    compares: int = 0
    stages: int = 0
    copies: int = 0
    drops: int = 0


def _inside(x, bounds):
    lo, hi = bounds
    return (lo is None or lo <= x) and (hi is None or x <= hi)


def _meet(a, b):
    lo, hi = a
    x, y = b
    if x is not None and (lo is None or lo < x):
        lo = x
    if y is not None and (hi is None or y < hi):
        hi = y
    return lo, hi


class Pipeline:
    """See idea.md for the integer-source and pure-lane contract."""

    def __init__(self, sources, width, classify, stages, mode="gate"):
        if mode not in MODES:
            raise ValueError(mode)
        self.x = list(sources)
        self.width, self.classify, self.steps = width, classify, tuple(stages)
        self.mode = mode
        self.gated = mode in ("gate", "auto")
        self.streak = 0
        self.trials = 0
        self.work = Work()
        self.out = [None] * width
        if mode != "direct":
            self.users = [{} for _ in self.x]
            self.deps = [()] * width
            self.keys = [None] * width
            if self.gated:
                self.limit = [_ANY] * len(self.x)
        self._run(range(width), initial=True)
        self.setup, self.work = self.work, Work()

    def _plain(self, s, cut=None):
        self.work.reads += 1
        x = self.x[s]
        return x if cut is None else x < cut

    def _record(self, s, cut=None):
        result = self._plain(s, cut)
        if self.mode == "index":
            self.trace[s] = _ANY
            return result
        if cut is None:
            region = (result, result)
        else:
            region = (None, cut - 1) if result else (cut, None)
        self.trace[s] = _meet(self.trace.get(s, _ANY), region)
        self.work.meets += 1
        return result

    def _refresh(self, i):
        self.trace = {}
        key = self.classify(i, self._record)
        # Replace the trace even when the key compares equal.
        for s in self.deps[i]:
            del self.users[s][i]
            self.work.unlinks += 1
        self.deps[i] = tuple(self.trace)
        for s, bounds in self.trace.items():
            self.users[s][i] = bounds
            self.work.links += 1
            if self.gated:
                # Removed restrictions on other slots may stay until a miss.
                self.limit[s] = _meet(self.limit[s], bounds)
                self.work.meets += 1
        self.trace = None
        return key

    def _run(self, lanes, initial=False):
        changed = 0
        for i in lanes:
            self.work.roots += 1
            if self.mode == "direct":
                value = self.classify(i, self._plain)
            else:
                value = self._refresh(i)
                if not initial:
                    self.work.compares += 1
                    if self.keys[i] == value:
                        continue
                self.keys[i] = value
            changed += 1
            for step in self.steps:
                value = step(i, value)
                self.work.stages += 1
            self.out[i] = value
        if initial or changed:
            self.answer = tuple(self.out)
            self.work.copies += self.width
        if self.mode == "auto" and not initial:
            self.streak = self.streak + 1 if changed == self.width else 0
            if self.streak == 2:
                self.work.drops += sum(map(len, self.users))
                del self.users, self.deps, self.keys
                self.limit = None
                self.mode = "direct"
                self.gated = False

    def _notify(self, s, todo):
        x = self.x[s]
        if self.gated:
            self.work.probes += 1
            if _inside(x, self.limit[s]):
                self.work.hits += 1
                self.work.avoided += len(self.users[s])
                return
            self.limit[s] = _ANY
        for i, bounds in self.users[s].items():
            self.work.visits += 1
            if self.mode != "index":
                self.work.tests += 1
                if _inside(x, bounds):
                    if self.gated:
                        self.limit[s] = _meet(self.limit[s], bounds)
                        self.work.meets += 1
                    continue
            self.work.dirty += 1
            todo.add(i)

    def apply(self, edits):
        """Apply a batch of (distinct slot, integer value) replacements."""
        todo = set()
        changed = False
        for s, x in edits:
            self.work.edits += 1
            if x != self.x[s]:
                self.x[s] = x
                self.work.writes += 1
                changed = True
                if self.mode != "direct":
                    self._notify(s, todo)
        # Only now do classifiers see the new snapshot.
        if changed:
            self._run(range(self.width) if self.mode == "direct" else sorted(todo))
            if self.mode == "auto" and self.gated:
                self.trials += 1
                # Every read already costs one meet in the edge-only method.
                extra_meets = self.work.meets - self.work.reads
                if self.trials >= 2 and self.work.avoided < self.work.probes + extra_meets:
                    self.gated = False
                    self.limit = None
        return self.answer


def _quote(i, read):
    column = 1 if read(0, 1) else 2
    discount = read(column, 10 * (i + 1))
    return 10000 + 10 * i - 500 * discount + read(3 + i)


def _layout(i, read):
    columns = 1 if read(0, 640 + 8 * i) else 2
    return i % columns, i // columns, read(1 + i)


def _build(i, read):
    target = 1 if read(0, 1) else 2
    return (i, "small" if read(target, 10) else "large", read(3 + i))


def _stage(app, level):
    if app == "quote":
        return lambda i, v: (v * (1000 + (i + level) % 7) + 500) // 1000
    if app == "layout":
        return lambda i, v: (v[0] + level, v[1] + v[2], v[2])
    return lambda i, v: v + ((i + level) % 5,)


def cases(width=96, depth=16):
    """Small complete traces, including workloads hostile to the index."""
    rows = range(64)
    base = [0, 3, 3] + [0] * width
    tiers = tuple(_stage("quote", j) for j in range(depth))
    yield "quotes", base, _quote, tiers, [
        [(1, 15 if t in (15, 47) else 1 + t % 7)] for t in rows]
    yield "layout", [800] + [2] * width, _layout, tuple(
        _stage("layout", j) for j in range(depth)), [
        [(1 + t % width, 9)] if t % 16 == 15 else [(0, 801 + t % 7)] for t in rows]
    yield "build", base, _build, tuple(_stage("build", j) for j in range(depth)), [
        [(0, (t // 16 + 1) % 2)] if t % 16 == 0 else [(1, 1 + t % 7)] for t in rows]
    yield "sweep", base, _quote, tiers, [[(1, 10 * (t + 1))] for t in rows]
    flips = [[(1, 0 if t % 2 else 10 * width)] for t in rows]
    yield "flip", base, _quote, tiers, flips
    yield "shift", base, _quote, tiers, flips[:2] + [[(1, 1 + t % 7)] for t in range(62)]
    yield "dense", base, _quote, tiers, [
        [(i + 3, 1 + t % 2) for i in range(width)] for t in rows]


def demonstrate():
    width = 96
    print("case mode", *vars(Work()))
    for name, x, root, steps, batches in cases(width):
        engines = [Pipeline(x, width, root, steps, m) for m in MODES]
        assert all(p.answer == engines[0].answer for p in engines)
        for batch in batches:
            expected = engines[0].apply(batch)
            for p in engines[1:]:
                actual = p.apply(batch)
                if actual != expected:
                    raise AssertionError((name, p.mode, batch, expected, actual))
        edge, gate = engines[2].work, engines[3].work
        assert edge.visits == gate.avoided + gate.visits
        assert (edge.roots, edge.stages) == (gate.roots, gate.stages)
        for mode, p in zip(MODES, engines):
            if name in ("quotes", "layout", "build"):
                print(name + "-setup", mode, *vars(p.setup).values())
            print(name, mode, *vars(p.work).values())


if __name__ == "__main__":
    demonstrate()
