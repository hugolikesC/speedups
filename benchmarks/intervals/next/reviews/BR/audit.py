"""Differential audit of interval engines using a carton packing log."""

from collections import Counter
import importlib.util
from random import Random
import sys


MAX = (1 << 63) - 1


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise AssertionError('opaque operand used outside its contract')

    __setattr__ = __delattr__ = __repr__ = __bool__ = __iter__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


def scanner(capacity):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
            raise AssertionError('invalid scan arguments')
        lines = []
        for position, item in enumerate(piece, offset):
            if item.value:
                boxes, end = divmod(state + item.value, capacity)
            else:
                # A closeout ships any partial carton and clears the line.
                boxes, end = int(state != 0), 0
            lines.append((position, item.value, 1, state, end, boxes, True))
            state = end
        return state, Opaque(tuple(lines))

    return scan


def join(left, right):
    # Concatenate station logs, coalescing adjacent pulses at the same station.
    a, b = left.value, right.value
    if not a or not b or a[-1][:2] != b[0][:2]:
        return Opaque(a + b)
    x, y = a[-1], b[0]
    merged = (x[0], x[1], x[2] + y[2], x[3], y[4], x[5] + y[5],
              x[6] and y[6] and x[4] == y[3])
    return Opaque(a[:-1] + (merged,) + b[1:])


def expected(data, op, args, capacity):
    # Independent cumulative inventory, with repetitions counted in bulk.
    if op == 'replace':
        for i, item in args[0]:
            data[i] = item.value
        return None
    if op == 'clear':
        return None
    start, limit, total = args
    if op == 'query':
        positions, pulses = range(start, limit), 1
    else:
        positions, pulses = ((start,) if limit else ()), limit
    lines = []
    for i in positions:
        old = total
        if data[i]:
            total += pulses * data[i]
        else:
            # Count unused space up to the next carton boundary once.
            total += (-total) % capacity
        lines.append((i, data[i], pulses, old % capacity, total % capacity,
                      total // capacity - old // capacity, True))
    return total % capacity, tuple(lines)


def verify(reply, wanted, unit):
    if wanted is None:
        if reply is not None:
            raise AssertionError('non-None mutator reply')
        return
    state, lines = wanted
    if (type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int
            or reply[0] != state or type(reply[1]) is not Opaque):
        raise AssertionError('wrong reply shape, state type or final state')
    log = reply[1].value
    if type(log) is not tuple or len(log) != len(lines):
        raise AssertionError('wrong number or type of runs')
    if not lines and reply[1] is not unit:
        raise AssertionError('empty input did not return supplied identity')
    for i, (actual, target) in enumerate(zip(log, lines)):
        if (type(actual) is not tuple or actual != target
                or any(type(x) is not type(y) for x, y in zip(actual, target))):
            raise AssertionError(('expected log entry', i, target, 'received', actual))


def exercise(base, candidate, name, items, capacity, width, operations):
    unit = Opaque(())
    init = items, scanner(capacity), join, unit
    options = dict(width=width, states=capacity)
    engines = (('original', base(*init, **options)),
               ('candidate', candidate.make(base, *init, **options)))
    data = [x.value for x in items]
    saved = []
    counts = Counter()
    for number, (op, *args) in enumerate(operations, 1):
        counts[op] += 1
        want = expected(data, op, args, capacity)
        for tag, engine in engines:
            try:
                reply = getattr(engine, op)(*args)
                verify(reply, want, unit)
            except Exception as exc:
                raise AssertionError((name, tag, number, op)) from exc
            if want is not None:
                saved.append((tag, number, reply, want))
    del engines, engine
    for tag, number, reply, want in saved:
        try:
            verify(reply, want, unit)
        except Exception as exc:
            raise AssertionError((name, tag, number, 'saved reply')) from exc
    print(name, dict(counts), 'saved', len(saved))
    return counts


def ordinary(n, capacity):
    rng = Random(1)
    yield 'query', 0, n, 0
    yield 'repeat', 0, 0, capacity - 1
    yield 'replace', ()
    for step in range(120):
        p = rng.randrange(n)
        q = rng.randrange(capacity)
        if step in (37, 85):
            yield 'clear',
        elif step % 9 == 1:
            yield 'replace', ((p, Opaque(1 + rng.randrange(18))),
                              ((p + 1) % n, Opaque(2 + rng.randrange(12))))
        elif step % 4 == 2:
            yield 'repeat', p, rng.randrange(1, 300), q
        else:
            yield 'query', p, min(n, p + rng.randrange(31)), q
    for q in range(capacity):
        yield 'query', n, n, q
        yield 'query', 0, n, q


def cuts(items):
    # Width 11 does not generally align with the cuts at 32, 64 and 128.
    n = len(items)
    yield 'query', 0, n, 0
    yield 'replace', ((132, Opaque(21)),)
    yield 'query', 0, n, 0
    yield 'repeat', 64, 511, 0
    for lo, hi in ((56, 72), (55, 73), (56, 74)):
        yield 'query', lo, hi, 0
    for left in (1, 10, 11, 12, 21, 22, 23, 44, 63, 64):
        for right in (64, 44, 23, 22, 21, 12, 11, 10, 1):
            yield 'query', 64-left, 64+right, 0
    grid = ((5, 64), (5, 65), (5, 128), (5, 129), (6, 129), (5, 133),
            (32, 96), (65, 128), (66, 128), (0, n))
    for edits in ((), ((64, items[64]),), ((64, Opaque(0)), (64, items[64])),
                  ((63, Opaque(41)), (64, Opaque(42))),
                  ((64, items[63]), (64, Opaque(29)), (132, Opaque(33))),
                  tuple((63, Opaque(i)) for i in range(1, 9))):
        yield 'replace', edits
        for lo, hi in grid:
            yield 'query', lo, hi, 0
        yield 'repeat', 64, 511, 0
    yield 'clear',
    yield 'query', 5, 133, 0
    yield 'repeat', 64, 511, 0


def powers():
    # A unit feeder cycles through all 15 fill states. Keep the same object
    # at many offsets, edit one position and revisit old counts.
    for i in range(13):
        yield 'repeat', i, MAX, i
    for q in (0, 1, 7, 14):
        for count in (0, 1, 2, 31, 32, 33, 1 << 62, MAX-1, MAX):
            yield 'repeat', 3, count, q
    yield 'replace', ((3, Opaque(2)), (3, Opaque(5)), (3, Opaque(15)))
    yield 'repeat', 3, MAX, 14
    yield 'repeat', 4, MAX, 14
    yield 'query', 0, 13, 14
    yield 'replace', ((3, Opaque(0)),)
    yield 'repeat', 3, MAX, 14
    yield 'repeat', 3, MAX, 0
    yield 'query', 0, 13, 14
    yield 'clear',
    yield 'repeat', 3, MAX, 14


def pressure():
    # Different endpoint pairs, two per cut. The second grows both arms.
    for width in (1024, 512, 256, 128, 64, 32):
        for a in range(0, 1537 - width, width):
            yield 'query', a, a + width, 0
            yield 'query', a + 1, a + width, 0
    yield 'query', 0, 1024, 0
    yield 'query', 2, 1024, 0
    yield 'replace', ((511, Opaque(39)), (512, Opaque(3)))
    yield 'query', 2, 1024, 0


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, target):
    base = load('original_interval', original).Interval
    candidate = load('reviewed_candidate', target)
    items = tuple(Opaque(i % 10) for i in range(133))
    jobs = (
        ('production', items, 12, 7, ordinary(len(items), 12)),
        ('boundaries', items, 1, 11, cuts(items)),
        ('cycles', (Opaque(1),) * 13, 15, 3, powers()),
        ('turnover', (Opaque(2),) * 1537, 1, 1, pressure()),
        ('empty', (), 5, 1, (('query', 0, 0, 4), ('clear',), ('replace', ()),
                             ('query', 0, 0, 3))),
    )
    total = Counter()
    for job in jobs:
        total.update(exercise(base, candidate, *job))
    print('Passed', sum(total.values()), 'operations per engine', dict(total))


if __name__ == '__main__':
    main(*sys.argv[1:])
