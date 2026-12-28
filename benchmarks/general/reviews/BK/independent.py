"""Validate ordered document fields after edits. Optional --target adds Reuse."""

import sys
from dataclasses import dataclass


@dataclass
class Work:
    puts: int = 0
    calls: int = 0
    reads: int = 0
    marks: int = 0
    added: int = 0
    dropped: int = 0
    visits: int = 0
    tests: int = 0
    opened: int = 0
    closed: int = 0


class Direct:
    def __init__(self, cells, queries):
        self.cells = list(cells)
        self.queries = tuple(queries)
        self.work = Work()

    def put(self, i, value):
        self.cells[i] = value
        self.work.puts += 1

    def read(self, i):
        self.work.reads += 1
        return self.cells[i]

    def pull(self, q):
        self.work.calls += 1
        return self.queries[q](self.read)


class Subscribers(Direct):
    """bad[q] counts distinct recorded keys differing from their saved value."""

    def __init__(self, cells, queries):
        super().__init__(cells, queries)
        self.cache = [None] * len(self.queries)
        self.bad = [0] * len(self.queries)
        self.watch = {}

    def put(self, i, value):
        old = self.cells[i]
        super().put(i, value)
        bucket = self.watch.get(i)
        if bucket:
            self.work.visits += len(bucket)
            for q, expected in bucket.items():
                self.bad[q] += (value != expected) - (old != expected)

    def pull(self, q):
        w = self.work
        if self.cache[q] is not None:
            w.tests += 1
            if not self.bad[q]:
                return self.cache[q][1]
            seen, _ = self.cache[q]
            w.dropped += len(seen)
            for i in seen:
                bucket = self.watch[i]
                del bucket[q]
                if not bucket:
                    del self.watch[i]
                    w.closed += 1
            self.bad[q] = 0

        seen = {}

        def get(i):
            value = self.read(i)
            seen[i] = value
            w.marks += 1
            return value

        w.calls += 1
        result = self.queries[q](get)
        for i, value in seen.items():
            bucket = self.watch.get(i)
            if bucket is None:
                bucket = self.watch[i] = {}
                w.opened += 1
            bucket[q] = value
        w.added += len(seen)
        self.cache[q] = seen, result
        return result


class Fold:
    """Coalesce at most limit distinct pending keys before the next observer."""

    def __init__(self, base, limit=64):
        self.base = base
        self.limit = limit
        self.pending = {}
        self.direct = False
        self.assigns = self.checked = self.pops = self.spills = 0
        self.flushes = self.peak = 0

    def _flush(self):
        if self.pending:
            self.flushes += 1
            self.checked += len(self.pending)
            for i, value in self.pending.items():
                if self.base.cells[i] != value:
                    self.base.put(i, value)
            self.pending.clear()

    def put(self, i, value):
        if not self.direct:
            # Reinsertion preserves LAST-write order among forwarded keys.
            self.pops += 1
            if self.pending.pop(i, None) is None and len(self.pending) == self.limit:
                self._flush()
                self.spills += 1
                self.direct = True
        if self.direct:
            self.base.put(i, value)
        else:
            self.pending[i] = value
            self.assigns += 1
            self.peak = max(self.peak, len(self.pending))

    def pull(self, q):
        self._flush()
        self.direct = False
        return self.base.pull(q)


PAGES, WIDTH = 16, 64
FIRST = 1 + PAGES
FIELDS = tuple(range(WIDTH)) + (3, 1, 3, 0)


def template(q):
    """Each page selects one of two field banks, preserving repeated slots."""
    def expand(get):
        style = get(0)
        if style == 0:
            return ()
        bank = get(1 + q) % 2
        start = FIRST + (2 * q + bank) * WIDTH
        return (style,) + tuple(get(start + j) for j in FIELDS)
    return expand


def inputs():
    cells = [1] + [0] * PAGES + list(range(2 * PAGES * WIDTH))
    return cells, tuple(template(q) for q in range(PAGES))


def cases():
    # Each event is (ordered puts, ordered pulls). Only single operations reach engines.
    pages = tuple(range(PAGES))
    unused = FIRST + WIDTH
    last = unused - 1
    rounds = range(1, 17)
    cold = [((), pages)]
    for width in (1, 64):
        yield f'inactive-{width}', cold + [
            ([(unused+j, -t) for j in range(width)], pages) for t in rounds]
    # Eight preview revisions of a shared style and 31 fields, then observe
    # the restored version. Every put changes the value at that instant.
    keys = (0,) + tuple(range(FIRST, FIRST + 31))
    cells, _ = inputs()
    preview = [(i, -v if v < 8 else cells[i]) for v in range(1, 9) for i in keys]
    yield 'restore', cold + [(preview, pages) for _ in rounds]
    yield 'shared', cold + [([(0, 1 + t % 2)], (t % PAGES,)) for t in rounds]
    # The first two cases permute identical writes. The third repeats a key.
    for case in ('buried', 'newest', 'repeat'):
        events = [((), (0,))]
        for t in rounds:
            writes = [(unused+j, -t) for j in range(63)]
            if case == 'repeat':
                writes.insert(0, (last, -100-t))
            writes.insert(0 if case == 'buried' else len(writes), (last, -t))
            events.append((writes, (0,)))
        yield case, events
    # A status pull separates an effective update and its later reassertion.
    events = [((), (0, PAGES))]
    for t in rounds:
        events.append(([(last, -t)], (PAGES,)))
        events.append(([(unused+j, -t) for j in range(63)] + [(last, -t)], (0,)))
    yield 'reassert', events
    # Toggling a single style collapses every query to one read and back.
    yield 'toggle', cold + [
        ([(0, 1-t % 2)] + [(unused+j, -t) for j in range(64)], pages)
        for t in rounds]


def mixed():
    # Include empty reads, changes across observations, duplicate pulls,
    # cold writes, changes to a selectable bank and abandoned inactive fields.
    for t in range(96):
        q = (7*t) % PAGES
        style = 0 if t % 11 == 0 else (t % 5) + 1
        key = FIRST + ((43*t) % (2 * WIDTH * PAGES))
        edits = [(key, -(1 << 70) + t), (1 + q, t // 3), (0, style)]
        if t % 7 == 0:
            edits.extend((FIRST + i, t - i) for i in range(80))
        yield edits, (q, q, (q+5) % PAGES, PAGES)


def play(engine, events, oracle=None):
    saved = []
    for writes, pulls in events:
        for i, value in writes:
            engine.put(i, value)
        for q in pulls:
            answer = engine.pull(q)
            if oracle is not None:
                assert type(answer) is tuple and answer == oracle[len(saved)]
            saved.append(answer)
    return saved


def row(name, engine):
    base = engine.base if isinstance(engine, Fold) else engine
    w = base.work
    common = (w.puts, w.calls, w.reads, w.marks, w.added, w.dropped)
    if isinstance(base, Subscribers):
        extra = (w.visits, w.tests, w.opened, w.closed, len(base.watch))
        assert sum(map(len, base.watch.values())) == w.added - w.dropped
    elif isinstance(base, Direct):
        extra = ()
    else:
        extra = (w.moves, w.stamps, w.recent, w.shared, w.prior, w.bypass, len(base.latest))
    if isinstance(engine, Fold):
        assert engine.peak <= engine.limit and not engine.pending
        extra += (engine.assigns, engine.checked, engine.pops,
                  engine.flushes, engine.spills, engine.peak)
    print(name, *common, '|', *extra)


def main(compare):
    methods = [('sub', Subscribers)]
    if compare:
        from experiment import Reuse
        methods += [('race', Reuse), ('guard', lambda c, f: Reuse(c, f, 'guard'))]
    cells, funcs = inputs()
    print('method basePuts calls reads marks added dropped | sub: visits tests opened closed liveBuckets')
    print('race/guard: moves stamps recent shared prior bypass index | fold suffix: assigns checked pops flushes spills peak')
    for label, events in [*cases(), ('mixed', list(mixed()))]:
        queries = funcs
        if label == 'mixed':
            queries += (lambda get: (),)
        elif label == 'reassert':
            queries += (lambda get: (get(0),),)
        direct = Direct(cells, queries)
        expected = play(direct, events)
        print(label, 'N Q puts pulls', len(cells), len(queries), direct.work.puts, len(expected))
        row('direct', direct)
        for name, method in methods:
            for wrapped in (False, True):
                if wrapped and name == 'guard':
                    continue
                engine = method(cells, queries)
                if wrapped:
                    engine = Fold(engine)
                answers = play(engine, events, expected)
                row(('fold+' if wrapped else '') + name, engine)
                del engine
                assert answers == expected
    print('Complete ordered results and retained replies agree.')


if __name__ == '__main__':
    main('--target' in sys.argv[1:])
