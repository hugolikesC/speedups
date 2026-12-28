"""Ordered ledger differential checks and callback counts, without clocks."""

import importlib.util
from random import Random
import sys

from candidate import make


class Box:
    """An immutable, unhashable object for both items and summaries."""
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise AssertionError('opaque object inspected or mutated')

    __setattr__ = __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = forbidden


class Ledger:
    # The contribution records length, net change and sum of running balances.
    def __init__(self, states):
        self.states = states
        self.scans = self.items = self.joins = 0

    def scan(self, piece, offset, q):
        if type(piece) is not tuple or not piece:
            raise AssertionError('expected a nonempty tuple')
        self.scans += 1
        self.items += len(piece)
        balance = area = 0
        for i, item in enumerate(piece, offset):
            balance += item.value - i + q
            area += balance
            q = (2*q + i + item.value) % self.states
        return q, Box((len(piece), balance, area))

    def join(self, left, right):
        self.joins += 1
        n, s, a = left.value
        m, t, b = right.value
        return Box((n + m, s + t, a + b + m*s))

    def costs(self):
        return self.scans, self.items, self.joins


def reference(items, positions, q, states):
    changes = []
    for i in positions:
        x = items[i].value
        changes.append(x + q - i)
        q = (x + i + q*2) % states
    n = len(changes)
    return q, (n, sum(changes), sum((n-j)*x for j, x in enumerate(changes)))


def repeated(data, i, count, q, states):
    if count < 128:
        return reference(data, [i] * count, q, states)
    # Three applications of q -> 2q + c give 8q + 7c, returning to q
    # for either state count used here. Each cycle raises the next baseline.
    turns, tail = divmod(count, 3)
    _, (_, net, area) = reference(data, [i] * 3, q, states)
    end, (_, extra, rest) = reference(data, [i] * tail, q, states)
    return end, (count, turns*net + extra,
                 turns*area + 3*net*turns*(turns-1)//2 + rest + tail*turns*net)


def verify(pair, expected, identity):
    if (type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not int
            or type(pair[1]) is not Box or type(pair[1].value) is not tuple
            or any(type(x) is not int for x in pair[1].value)
            or (pair[0], pair[1].value) != expected):
        raise AssertionError(('incorrect ledger', expected))
    if not expected[1][0] and pair[1] is not identity:
        raise AssertionError('lost supplied identity')


def stream(base, rng, n, width, states):
    data = [Box(rng.randrange(-20, 21)) for _ in range(n)]
    meter = Ledger(states)
    zero = Box((0, 0, 0))
    init = tuple(data), meter.scan, meter.join, zero
    engines = (make(base, *init, width=width, states=states),
               base(*init, width=width, states=states))
    saved = []

    def query(a, b, q=0):
        expected = reference(data, range(a, b), q, states)
        for engine in engines:
            pair = engine.query(a, b, q)
            verify(pair, expected, zero)
            saved.append((pair, expected))

    def repeat(i, count, q=0):
        expected = repeated(data, i, count, q, states)
        for engine in engines:
            pair = engine.repeat(i, count, q)
            verify(pair, expected, zero)
            saved.append((pair, expected))

    def replace(edits):
        for engine in engines:
            if engine.replace(edits) is not None:
                raise AssertionError('replace result')
        for i, value in edits:
            data[i] = value

    query(0, n)
    replace(())
    if n:
        for count in (0, 1, 2, 15, 16, 17, 255, 256, 257, 1 << 62, (1 << 63)-1):
            repeat(n-1, count, states-1)
        old = data[-1]
        replace(((n-1, old), (n-1, Box(9)), (n-1, old)))
        replace(((n-1, Box(2)), (n-1, Box(5))))
        repeat(n-1, (1 << 63)-1, states-1)
        for i in (n-1, n-1, 0, n//2, 0):
            replace(((i, Box(-i)),))
            query(0, n)
        replace(tuple((i, Box(i % 5)) for i in range(n)))
    if n <= 16:
        for a in range(n + 1):
            for b in range(a, n + 1):
                query(a, b, states-1)
    for step in range(180):
        q = rng.randrange(states)
        if step and step % 61 == 0:
            for engine in engines:
                if engine.clear() is not None:
                    raise AssertionError('clear result')
        if n and step % 17 == 0:
            replace(tuple((rng.randrange(n), Box(rng.randrange(-9, 10)))
                          for _ in range(rng.randrange(1, 7))))
        if n and step % 5 == 1:
            repeat(rng.randrange(n), rng.randrange(2048), q)
        elif step % 7 == 0:
            query(0, n, q)
        else:
            a, b = sorted((rng.randrange(n+1), rng.randrange(n+1)))
            query(a, b, q)
    del engines
    for pair, expected in saved:
        verify(pair, expected, zero)
    return len(saved)


def optional_output(base):
    # None is a legal contribution even for nonempty fragments.
    def scan(piece, offset, state):
        return state, tuple(i for i, x in enumerate(piece, offset) if x.value) or None

    def join(a, b):
        return (a or ()) + (b or ()) or None

    off, on = Box(0), Box(1)
    data = (off,) * 41
    a, b = (make(base, data, scan, join, None, width=3) for _ in range(2))
    for v in (a, b):
        for lo in range(12):
            if v.query(lo, 40) != (0, None):
                raise AssertionError('missing fragment')
        v.query(0, 41)
    a.replace(((3, on), (31, on)))
    saved = a.query(0, 41)
    a.replace(((3, off), (8, on)))
    if a.query(0, 41) != (0, (8, 31)) or b.query(0, 41) != (0, None):
        raise AssertionError('separate instances')
    if a.repeat(8, 3) != (0, (8, 8, 8)) or saved != (0, (3, 31)):
        raise AssertionError('position or saved reply')


def transient(base):
    # Each step contributes the incoming queue length, then removes one
    # item if possible. A long transient ends at an absorbing state.
    def scan(piece, offset, state):
        acc = 0
        for _ in piece:
            acc += state
            state = max(0, state - 1)
        return state, acc

    view = make(base, (Box(0),), scan, lambda a, b: a + b, 0, states=19)
    for start in range(19):
        for n in (1, 7, 17, 18, 19, 4097, (1 << 63) - 1):
            used = min(start, n)
            want = start - used, used * (2 * start - used + 1) // 2
            if view.repeat(0, n, start) != want:
                raise AssertionError('transient')


def diagnostic(factory, start, steady, states=1):
    meter = Ledger(states)
    zero = Box((0, 0, 0))
    data = [Box(i % 11 - 5) for i in range(1024)]
    engine = factory(tuple(data), meter.scan, meter.join, zero, width=8, states=states)

    def run(ops):
        for kind, x, y, q in ops:
            if kind == 'repeat':
                pair = engine.repeat(x, y, q)
                expected = repeated(data, x, y, q, states)
            else:
                if kind == 'edit':
                    data[x] = Box(y)
                    engine.replace(((x, data[x]),))
                    x, y = 0, len(data)
                pair = engine.query(x, y, q)
                expected = reference(data, range(x, y), q, states)
            verify(pair, expected, zero)

    run(start)
    setup = meter.costs()
    run(steady)
    return setup, tuple(end - old for end, old in zip(meter.costs(), setup))


def compare(base):
    entire = ('query', 0, 1024, 0)
    local = (entire, ('edit', 57, -50, 0))
    counts = [('repeat', 5, k, q) for k in (63, 255, 511, 4095) for q in range(7)]
    jobs = (
        ('crossing', [('query', 0, 1016, 0), ('query', 8, 1016, 0)],
         [('query', 8*i, 1024-8*j, 0) for i in range(2, 12) for j in range(2, 12)], 1),
        ('fragments', [('query', 0, 1016, 0), ('query', 8, 1016, 0)],
         [('query', 8*i-1, 1025-8*j, 0) for i in range(2, 12) for j in range(2, 12)], 1),
        ('local', local, [('edit', 56+i%8, i, 0) for i in range(100)], 1),
        ('counts', counts, counts * 4, 7),
        ('wandering', local, [('edit', 74, -51, 0)], 1),
    )
    print('Each pair gives startup then further (scan calls, input items, join calls)')
    for name, start, steady, states in jobs:
        ref = diagnostic(base, start, steady, states)
        new = diagnostic(lambda *a, **kw: make(base, *a, **kw), start, steady, states)
        print(name, len(start), len(steady), 'original', ref, 'candidate', new)


def main(path):
    spec = importlib.util.spec_from_file_location('trusted_interval', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    optional_output(base)
    transient(base)
    checks = 0
    for seed in (1, 2):
        rng = Random(seed)
        for states in (1, 7):
            for n, width in ((0, 3), (1, 1), (13, 1), (16, 3), (67, 6), (129, 11), (31, 128)):
                checks += stream(base, rng, n, width, states)
    print('Verified', checks, 'immediate and retained replies')
    compare(base)


if __name__ == '__main__':
    main(sys.argv[1])
