"""Run with the path to the trusted interval.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError('inspected an opaque value')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = forbidden


def join(a, b):
    # (length, sum, sum of zero-based position times value)
    n, x, u = a
    m, y, v = b
    return Opaque((n + m, x + y, u + v + n * y))


def scanner(states):
    def scan(piece, offset, state):
        assert type(piece) is tuple and len(piece) > 0
        total = weighted = 0
        for j, item in enumerate(piece):
            val = item[0]
            x = val + state - (offset + j) * 2
            total += x
            weighted += j * x
            state = (state * (val % 4) + val + offset + j) % states
        return state, Opaque((len(piece), total, weighted))
    return scan


def plain(pair):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and type(pair[1]) is Opaque
    assert all(type(x) is int for x in pair[1])
    return pair[0], tuple(pair[1])


def exercise(base, seed, states, n, width):
    rng = Random(seed)

    def pick(stop):
        return int(rng.random() * stop)

    items = tuple(Opaque((pick(31) - 15,)) for _ in range(n))
    scan = scanner(states)
    identity = Opaque((0, 0, 0))
    opts = dict(width=width, states=states)
    engine = make(base, items, scan, join, identity, **opts)
    original = base(items, scan, join, identity, **opts)
    shadow = make(base, items, scan, join, identity, **opts)
    current = list(items)
    saved = []

    def query(lo, hi, q):
        want = (q, identity) if lo == hi else scan(tuple(current[lo:hi]), lo, q)
        answer = engine.query(lo, hi, q)
        assert plain(answer) == plain(want) == plain(original.query(lo, hi, q))
        saved.append((answer, plain(want)))

    def run(i, length, q):
        answer = engine.repeat(i, length, q)
        want = original.repeat(i, length, q)
        assert plain(answer) == plain(want)
        if length <= 80:
            end, acc = q, identity
            for _ in range(length):
                end, part = scan((current[i],), i, end)
                acc = join(acc, part)
            assert plain(answer) == plain((end, acc))
        saved.append((answer, plain(want)))

    def edit(changes):
        assert engine.replace(changes) is None
        assert original.replace(changes) is None
        for i, x in changes:
            current[i] = x

    query(0, 0, 0)
    query(0, n, 0)
    if n:
        # Vary cover alignment, state and the number of writes per query.
        for t in range(60):
            for _ in range(t % 5):
                i = pick(n)
                edit(((i, Opaque((t,))),))
            left, right = pick(n // 3 + 1), n - pick(n // 3 + 1)
            query(left, right, pick(states))
            if t % 9 == 0:
                query(0, n, 0)
        for q in range(states):
            for count in (0, 1, 2, 5, 2 * states - 1, 2 * states, 73, (1 << 63) - 1):
                run(n - 1, count, q)
        for t in range(140):
            i = pick(n)
            q = pick(states)
            if t % 4 == 0:
                j = pick(n)
                edit(((i, Opaque((1,))), (j, current[j]), (i, Opaque((t - 2,)))))
            if t % 17 == 0:
                edit(tuple((p, Opaque((pick(8),))) for p in range(0, n, width)))
            if t % 41 == 0:
                assert engine.clear() is None and original.clear() is None
            run(i, pick(73), q)
            run(n - 1, 199, q)
            query(0, n, q)
            lo = pick(n + 1)
            query(lo, lo + pick(n - lo + 1), q)
            query(n // 8, n - n // 6, q)
            query(n // 8, n - n // 6, q)
        assert plain(shadow.query(0, n)) == plain(scan(items, 0, 0))
    edit(())
    assert engine.clear() is None
    del engine, shadow, original
    assert all(plain(pair) == want for pair, want in saved)


def empty_value(base):
    # None is a legal contribution, even on a nonempty scan.
    def scan(piece, offset, q):
        return q, True if sum(piece) % 2 else None

    def merge(a, b):
        return None if a is b else True

    values = (2,) * 1024
    view = make(base, values, scan, merge, None, width=32)
    assert view.query(0, 1024)[1] is None
    assert view.repeat(0, 10**12)[1] is None
    view.replace(((0, 7),))
    assert view.query(0, 1024)[1] is True
    assert view.repeat(0, 10**12 + 1)[1] is True
    assert view.query(10, 10)[1] is None


def rejection(base):
    # Distinct incoming states prevent a matching cell from being reused.
    seen = []

    def scan(piece, offset, q):
        seen.append(len(piece))
        return q, sum(piece)

    data = tuple(range(1024))
    view = make(base, data, scan, int.__add__, 0, width=32, states=10)
    for q in range(8):
        seen.clear()
        assert view.query(0, 768, q) == (q, sum(data[:768]))
        if 3 <= q <= 6:
            assert seen == [768]

    # A refresh split across many edit calls still bypasses the index.
    for i in range(0, 1024, 32):
        view.replace(((i, -1),))
    seen.clear()
    expected = sum(data) - sum(data[::32]) - 32
    assert view.query(0, 1024) == (0, expected)
    assert seen == [1024]


def counts(factory):
    calls = [0, 0, 0]

    def scan(piece, offset, q):
        calls[0] += 1
        calls[1] += len(piece)
        return q, sum(piece)

    def add(x, y):
        calls[2] += 1
        return x + y

    data = tuple(range(4096))
    view = factory(data, scan, add, 0, width=64)
    result = []
    total = sum(data)
    for changes, delta in (((), 0), (((0, -1),), -1), (((0, -2),), -1),
                           ((), 0), (((4095, 0),), -4095)):
        calls[:] = (0, 0, 0)
        view.replace(changes)
        total += delta
        assert view.query(0, 4096) == (0, total)
        result.append(tuple(calls))

    def step(piece, offset, q):
        calls[0] += 1
        calls[1] += len(piece)
        return (q + 1) % 17, q

    view = factory((None,), step, add, 0, states=17)
    count = 1 << 60
    cycles, tail = divmod(count, 17)
    calls[:] = (0, 0, 0)
    assert view.repeat(0, count) == (tail, cycles * sum(range(17)) + sum(range(tail)))
    result.append(tuple(calls))
    return result


def main(path):
    spec = spec_from_file_location('original_interval', path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for seed in (1, 2):
        for states, size, width in ((3, 0, 1), (8, 1, 1), (1, 513, 32),
                                    (5, 1307, 51), (11, 4099, 64)):
            exercise(base, seed, states, size, width)
    empty_value(base)
    rejection(base)
    print('scan calls, scanned items, joins')
    print('original', counts(base))
    print('candidate', counts(lambda *a, **kw: make(base, *a, **kw)))
    print('ok')


if __name__ == '__main__':
    main(argv[1])
