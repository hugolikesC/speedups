"""Ordered differential replay. Optionally pass the reviewed module's directory."""

import sys
from collections import deque
from itertools import product


class _Record:
    def __init__(self, cells):
        self.cells = cells
        self.keys = {}

    def __getitem__(self, key):
        self.keys[key] = None
        return self.cells[key]


class Dependencies:
    """Keep proofs for clean losing rows as well as the current winner."""

    def __init__(self, cells, n, test, reduce):
        self.cells = list(cells)
        self.n, self.test, self.goal = n, test, reduce is any
        self.winner = None
        self.cursor = 0
        self.forward, self.reverse, self.dirty = {}, {}, deque()
        self.invalidated = self.linked = self.unlinked = self.peak = 0

    def apply(self, edits):
        for key, value in edits:
            self.cells[key] = value
            # Detach each invalid row immediately, even across repeated writes.
            for row in self.reverse.pop(key, ()):
                keys = self.forward.pop(row)
                for other in keys:
                    if other != key:
                        users = self.reverse[other]
                        del users[row]
                        if not users:
                            del self.reverse[other]
                self.dirty.append(row)
                if row == self.winner:
                    self.winner = None
                self.invalidated += 1
                self.unlinked += len(keys)
        if self.winner is not None:
            return self.goal
        while self.dirty or self.cursor < self.n:
            if self.dirty:
                row = self.dirty.popleft()
            else:
                row = self.cursor
                self.cursor += 1
            record = _Record(self.cells)
            value = self.test(record, row)
            self.forward[row] = record.keys
            for key in record.keys:
                users = self.reverse.get(key)
                if users is None:
                    users = self.reverse[key] = {}
                users[row] = None
            self.linked += len(record.keys)
            self.peak = max(self.peak, self.linked - self.unlinked)
            if value == self.goal:
                self.winner = row
                return self.goal
        return not self.goal


class Owners:
    """Independent baseline when each key has a known owner or affects all."""

    def __init__(self, cells, n, test, reduce, width):
        self.cells, self.flags = list(cells), bytearray(n)
        self.test, self.goal, self.width = test, reduce is any, width
        self.total = self.probes = self.adds = 0
        self.first = True

    def apply(self, edits):
        full = self.first
        dirty = set()
        for key, value in edits:
            self.cells[key] = value
            if not full:
                row = key // self.width
                self.probes += 1
                if row >= len(self.flags):
                    full = True
                else:
                    dirty.add(row)
                    self.adds += 1
        for row in range(len(self.flags)) if full else dirty:
            flag = self.test(self.cells, row) == self.goal
            self.total += flag - self.flags[row]
            self.flags[row] = flag
        self.first = False
        return self.goal if self.total else not self.goal


class Meter:
    def __init__(self, predicate):
        self.test = predicate
        self.calls = self.reads = 0

    def __call__(self, data, row):
        self.calls += 1
        self.data = data
        answer = self.test(self, row)
        self.data = None
        return answer

    def __getitem__(self, key):
        self.reads += 1
        return self.data[key]


def replay(cells, n, test, reduce, width, batches, decision):
    state = list(cells)
    engines = {}
    for name in (["owners", "links", "hint", "watch"] if decision else ["owners", "links"]):
        meter = Meter(test)
        args = cells, n, meter, reduce
        if name == "owners":
            engine = Owners(*args, width)
        elif name == "links":
            engine = Dependencies(*args)
        else:
            engine = decision(*args, watch=name == "watch")
        engines[name] = engine, meter, []
    raw = Meter(test)
    expected = []
    for edits in batches:
        for key, value in edits:
            state[key] = value
        expected.append(reduce(raw(state, i) for i in range(n)))
        for name, (runner, _, saved) in engines.items():
            saved.append(runner.apply(edits))
            assert saved[-1] is expected[-1], (name, len(saved), edits)
    stats = {"scan": (raw.calls, raw.reads)}
    for name, (runner, meter, saved) in engines.items():
        if name == "links":
            assert sum(map(len, runner.reverse.values())) == runner.linked - runner.unlinked
            assert len(runner.forward) + len(runner.dirty) == runner.cursor
            extra = (runner.linked, runner.unlinked, runner.peak, runner.invalidated,
                     len(runner.dirty), runner.cursor)
        elif name == "owners":
            extra = runner.probes, runner.adds
        else:
            w = runner.work
            extra = (w.skipped, w.hits, w.probes, w.logs, w.traced, w.adds,
                     w.distinct, w.released, w.peak, w.installs)
        stats[name] = (meter.calls, meter.reads, *extra)
    retained = [entry[2] for entry in engines.values()]
    del engines, engine, runner
    assert all(sequence == expected for sequence in retained)
    return stats, sum(expected)


def schedules():
    # One selector and two eight-period calendars per room.
    n, width = 96, 17
    base = [0] + [1] * 5 + [0] * 3 + [1] * 4 + [0] * 4
    rooms = base * n

    def available(a, i):
        start = width * i
        j = start + 1 + 8 * a[start]
        return sum(a[j + t] for t in range(8)) >= 6

    def shared(a, i):
        start = width * i
        j = start + 1 + 8 * a[start]
        return sum(a[j + t] for t in range(8)) >= a[n * width]

    changes = [((width * (t % 64), 1 - (t // 64)),) for t in range(128)]
    for label, winner in (("front", 0), ("late", n - 1), ("none", None)):
        data = rooms.copy()
        if winner is not None:
            data[width * winner + 6] = 1
        edits = [((key + width, value),) for ((key, value),) in changes]
        yield label, data, n, available, any, width, edits

    # Some update batches leave no room eligible, others move the only winner.
    walk = []
    for t in range(128):
        row = (t % n) * width
        old = ((t - 1) % n) * width
        walk.append(((old + 6, 0), (row + 6, int(t % 8 != 7))))
    yield "walk", rooms, n, available, any, width, walk
    edits = [((n * width, 6 + t % 2),) for t in range(128)]
    yield "global", rooms + [7], n, shared, any, width, edits

    # A dedicated day pass or sufficient spot capacity in every hourly slot.
    # A cheaper alternative becomes available while the original stays valid.
    def bookable(a, i):
        j = 25 * i
        return a[j] > 0 or all(a[k] > 0 for k in range(j + 1, j + 25))

    pair = [0] * 26 + [1] * 24
    updates = [((26 + t % 24, 2 - (t // 24) % 2),) for t in range(127)]
    for label, first in (("pass", ((0, 1), (26, 2))), ("reverse", ((26, 2), (0, 1)))):
        yield label, pair, 2, bookable, any, 25, [(), first] + updates[1:]


def small(decision):
    # Every row can read the shared tail via a selector. Duplicate writes
    # restore the value or leave it changed. Check exact result order.
    def selected(a, i):
        k = 2 + a[i]
        return a[k] + a[k] + a[k] + a[k] > 0

    moves = [(), ((0, 1),), ((0, 0),), ((1, 1),), ((2, 0), (2, 1)),
             ((2, 1), (2, 0)), ((3, 1),), ((3, 0),) * 9]
    count = 0
    for reduce in (any, all):
        replay([], 0, selected, reduce, 1, [(), ()], decision)
        replay([0], 3, lambda a, i: i == 2, reduce, 1, [(), ((0, 1),)], decision)
        for state in product((0, 1), repeat=4):
            for suffix in product(moves, repeat=2):
                batches = ((), ((1, 0),), *suffix, ((0, 1), (0, 0)), ())
                replay(state, 2, selected, reduce, 1, batches, decision)
                count += 1
    return count


def main(decision=None):
    for label, *args in schedules():
        stats, positives = replay(*args, decision)
        print(label, "writes", sum(map(len, args[-1])), "true", positives)
        for name, numbers in stats.items():
            print(name, *numbers)
    print(small(decision), "selector histories and boundary checks passed")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
        from experiment import Decision
        main(Decision)
    else:
        main()
