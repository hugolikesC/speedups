"""Ordered carousel dispatches. Arguments: interval.py, then candidate.py."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    """Immutable input or contribution. Only the application reads value."""
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise AssertionError('opaque value inspected or changed')

    __setattr__ = __delattr__ = __bool__ = __iter__ = __getitem__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


def callbacks(bins, summary):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError('expected a nonempty tuple')
        rows = []
        for i, item in enumerate(piece, offset):
            move, units = item.value
            state = 0 if move is None else (state + move) % bins
            rows.append((i, state, units))
        if summary:
            return state, Box((rows[0], rows[-1], sum(r[2] for r in rows)))
        return state, Box(tuple(rows))

    def join(left, right):
        if left is None:
            return right
        if right is None:
            return left
        a, b = left.value, right.value
        if summary:
            return Box((a[0], b[1], a[2] + b[2]))
        return Box(a + b)

    return scan, join, None if summary else Box(())


def expected(data, bins, op, args, summary):
    """Independent receipts from cumulative travel or absolute visit number."""
    a, b, initial = args
    if op == 'repeat':
        step, units = data[a]
        if step is None:
            initial, step = (0 if b else initial), 0
        end = (initial + step * b) % bins
        if summary:
            if not b:
                return initial, None
            return end, ((a, (initial + step) % bins, units), (a, end, units), b * units)
        return end, tuple((a, (initial + step * t) % bins, units) for t in range(1, b + 1))

    travel = initial
    rows = []
    total = 0
    for j in range(a, b):
        step, units = data[j]
        travel = 0 if step is None else travel + step
        total += units
        rows.append((j, travel % bins, units))
    if summary:
        return travel % bins, (rows[0], rows[-1], total) if rows else None
    return travel % bins, tuple(rows)


def same(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    return x == y


def verify(answer, want, where):
    if type(answer) is not tuple or len(answer) != 2:
        raise AssertionError((where, 'reply shape'))
    state, value = answer
    if value is not None and type(value) is not Box:
        raise AssertionError((where, 'contribution type'))
    got = state, None if value is None else value.value
    if not same(got, want):
        raise AssertionError((where, 'expected', want, 'received', got))


def replay(base, make, name, bins, n, width, commands, summary=False):
    data = [(1 + i % 3, 1 + (5 * i) % 11) for i in range(n)]
    items = tuple(map(Box, data))
    args = (items,) + callbacks(bins, summary)
    ref = base(*args, width=width, states=bins)
    test = make(base, *args, width=width, states=bins)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, command in enumerate(commands, 1):
        op, *params = command
        counts[op] += 1
        if op == 'replace':
            edits = tuple((i, Box(row)) for i, row in params[0])
            for i, row in params[0]:
                data[i] = row
            params = (edits,)
        if op in ('query', 'repeat'):
            want = expected(data, bins, op, params, summary)
        for kind, engine in (('base', ref), ('candidate', test)):
            where = name, number, kind, command
            answer = getattr(engine, op)(*params)
            if op in ('query', 'repeat'):
                verify(answer, want, where)
                saved.append((answer, want, where))
            elif answer is not None:
                raise AssertionError((where, 'mutator returned a value'))
    print(name, *counts.values(), 'total', sum(counts.values()))
    return saved


def ordinary():
    # Preview growing sections of a packing schedule and amend the next
    # instruction just outside the current range before extending it.
    for shift in range(5):
        for end in range(5, 24, 3):
            yield 'query', 2, end, shift
            yield 'replace', ((end, (1 - shift, end + 2)),)
            yield 'query', 2, end + 1, shift
            yield 'repeat', end, shift + 2, shift
        yield 'query', 0, 29, shift
        yield 'repeat', 8, 6, shift
        yield 'repeat', 8, 7, shift
        yield 'replace', ((8, (2, 5)), (8, (-1, 9)))
        yield 'repeat', 8, 7, shift
        yield 'clear',
    yield 'replace', ()
    yield 'query', 29, 29, 4
    yield 'repeat', 0, 0, 1


def endpoints():
    # Sixteen states per start, ten starts, all crossing the same cut at 40.
    yield 'query', 0, 79, 0
    for lo in range(10):
        for state in range(16):
            yield 'query', lo, 51 + lo, state
    yield 'replace', ((51, (2, 50)), (51, (-2, 51)))
    yield 'query', 0, 51, 0
    yield 'query', 0, 54, 0
    yield 'replace', ((50, (1, 41)),)
    yield 'query', 0, 51, 0
    yield 'query', 0, 54, 0
    yield 'query', 8, 59, 7
    yield 'replace', ((0, (0, 60)), (78, (1, 70)))
    yield 'query', 8, 59, 7
    yield 'query', 7, 79, 7
    yield 'replace', tuple((i, (-1, i + 3)) for i in range(0, 79, 10))
    for state in (15, 9, 0):
        yield 'query', 0, 79, state
    yield 'clear',
    yield 'query', 7, 79, 7


def turnover():
    # Evict the original state from descendants but leave its ancestor hot.
    yield 'query', 0, 53, 0
    for state in range(1, 17):
        yield 'query', 0, 24, state
    for index in (2, 12, 52):
        yield 'replace', ((index, (0, 42)), (index, (-3, 105 + index)))
        yield 'query', 0, 53, 0
        yield 'query', 0, 24, 0
        yield 'query', 2, 53, 16
    yield 'repeat', 52, 37, 16
    yield 'clear',
    yield 'repeat', 52, 37, 16


def crossing():
    # All combinations split at position 24. Move a homing instruction
    # across that cut so the right side alternates between one and many
    # entry states, including different states from the same outer start.
    yield 'query', 0, 53, 0
    for edits in ((), ((23, (None, 7)),), ((23, (1, 5)), (24, (None, 8)))):
        yield 'replace', edits
        for state in (0, 3, 16):
            for lo in (1, 2, 5):
                for hi in (31, 39, 45):
                    yield 'query', lo, hi, state
        yield 'repeat', 23, 7, 16
        yield 'repeat', 24, 7, 16


def powers():
    # Cross the exact-answer cache boundary, then edit one powered index.
    for count in range(2, 136):
        yield 'repeat', 4, count, 3
    yield 'replace', ((3, (1, 2)),)
    yield 'repeat', 4, 127, 3
    yield 'replace', ((4, (3, 20)), (4, (-1, 10)))
    yield 'query', 2, 9, 3
    for count in (0, 1, 6, 7, 2**63 - 2, 2**63 - 1, 7):
        yield 'repeat', 4, count, 3
    yield 'clear',
    yield 'repeat', 4, 2**63 - 1, 3
    yield 'replace', ((4, (None, 12)),)
    yield 'repeat', 4, 0, 3
    yield 'repeat', 4, 2**63 - 1, 3


def main(base_path, candidate_path):
    base = load('original_interval', base_path).Interval
    make = load('evaluated_candidate', candidate_path).make
    sparse = [('repeat', i, 19, 256) for i in range(20)]
    sparse += [('repeat', 0, 19, 256), ('replace', ((0, (-3, 7)),)),
               ('repeat', 0, 19, 256), ('query', 0, 20, 256)]
    prepend = [('query', 10, 19, 0), ('replace', ((9, (4, 7)),)),
               ('query', 9, 19, 0), ('query', 5, 19, 0),
               ('replace', ((5, (3, 8)),)), ('query', 5, 19, 0)]
    empty = [('query', 0, 0, 0), ('replace', ()), ('clear',)]
    print('Per engine: stream query repeat replace clear')
    saved = []
    for args in (('ordinary', 5, 29, 4, ordinary()),
                 ('endpoint turnover', 16, 79, 5, endpoints()),
                 ('descendant eviction', 17, 53, 3, turnover()),
                 ('shared boundaries', 17, 53, 3, crossing()),
                 ('power turnover', 5, 9, 3, powers(), True),
                 ('sparse states', 257, 20, 2, sparse),
                 ('prepend', 1, 19, 4, prepend), ('empty', 1, 0, 1, empty)):
        saved.extend(replay(base, make, *args))
    for answer, want, where in saved:
        verify(answer, want, where)
    print(len(saved), 'retained replies verified')


if __name__ == '__main__':
    main(*sys.argv[1:])
