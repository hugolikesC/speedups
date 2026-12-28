"""Check two interval implementations against direct carton completion records."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


CAP = 12
MAX_COUNT = (1 << 63) - 1
EMPTY = (0, None, None, 0, 0, 0)


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def blocked(self, *args):
        raise AssertionError('unexpected operation on an opaque object')

    __setattr__ = __delattr__ = __eq__ = __lt__ = __gt__ = blocked
    __repr__ = __str__ = __iter__ = __getitem__ = __len__ = __bool__ = blocked


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    count = gap = positions = waiting = 0
    first = last = None
    for slot, batch in enumerate(piece, offset):
        made, state = divmod(state + batch.value, CAP)
        waiting += state
        if made:
            if last is None:
                first = slot
            else:
                gap = max(gap, slot - last)
            last = slot
            positions += slot * made
            count += made
    return state, Opaque((count, first, last, gap, positions, waiting))


def join(left, right):
    a, x, y, g, p, w = left.value
    b, u, v, h, q, t = right.value
    cross = u - y if a and b else 0
    return Opaque((a + b, x if a else u, v if b else y, max(g, h, cross), p + q, w + t))


def expected(data, op, start, stop, state=0):
    if op == 'repeat':
        units = data[start]
        total = state + stop * units
        closed = total // CAP
        # After CAP visits the fill level returns to its starting value.
        cycle = [(state + j * units) % CAP for j in range(1, CAP + 1)]
        waiting = (stop // CAP) * sum(cycle) + sum(cycle[:stop % CAP])
        slot = start if closed else None
        return total % CAP, (closed, slot, slot, 0, closed * start, waiting)

    # The oracle materializes every closing slot, including simultaneous ones.
    closed = []
    waiting = 0
    for i in range(start, stop):
        state += data[i]
        while state >= CAP:
            state -= CAP
            closed.append(i)
        waiting += state
    gap = max((b - a for a, b in zip(closed, closed[1:])), default=0)
    return state, (len(closed), closed[0] if closed else None,
                   closed[-1] if closed else None, gap, sum(closed), waiting)


def ordinary(n, width):
    yield 'query', (0, n)
    yield 'query', (n, n, 11)
    yield 'repeat', (n - 1, 0)
    yield 'replace', ((),)
    for day in range(10):
        slot = (day * 5 + 9) % n
        yield 'repeat', (slot, 2 + day, day)
        yield 'replace', (((slot, 5 + day), (n - 4, day % 3)),)
        yield 'query', (0, n)
        yield 'query', (day, day + 2 * width + 1, day)
        yield 'query', (n - 2 * width, n, day)
        yield 'repeat', (slot, 2 + day, day)
        if day in (3, 8):
            yield 'clear', ()


def adversarial(n, width):
    yield 'repeat', (2, MAX_COUNT, 5)
    yield 'replace', (((2, 21), (2, 7)),)
    yield 'repeat', (2, MAX_COUNT, 5)
    yield 'query', (0, n)
    # Train all six blocks, including the seven-slot final block. Grow the
    # edited interval first to the right, then left, then past the limit.
    for turn, col in enumerate((2, 2, 2, 3, 1, 4, 4, 0, 0, 0, 0, 0)):
        edits = []
        for j, block in enumerate(range(0, n, width)):
            p = block + col
            value = 1 + (turn * 7 + j) % 23
            edits.extend(((p, 0), (p, value)))
        yield 'replace', (tuple(reversed(edits)) if turn == 7 else tuple(edits),)
        for q in (0, 11, 0):
            yield 'query', (0, n, q)
            yield 'query', (width, n, q)
        yield 'query', (1, n - 1, 3)
        yield 'repeat', (col, MAX_COUNT - turn, 5)
        yield 'repeat', (col, MAX_COUNT - turn, 5)

    # Independently challenge the two clipped ends of long cached reads.
    left, right = 9, 9 + 2 * width
    spans = ((left, right), (left + 1, right), (left, right + 1), (0, n))
    for pos in ((left - 1, right), (left - 1, left, left + 1),
                (right + 1, right, right - 1), (left - 1, right)):
        for a, b in spans:
            yield 'query', (a, b, 7)
        yield 'replace', (tuple((p, 30 + i) for i, p in enumerate(pos)),)
        for a, b in spans:
            yield 'query', (a, b, 7)

    for i in range(36):
        yield 'query', (i, i + 2 * width, i % CAP)
    yield 'query', (0, 2 * width, 0)
    yield 'clear', ()
    yield 'query', (0, n, 4)
    # A whole carton changes the contribution while preserving the state
    # that enters the right side. A single unit changes that state as well.
    for p, v in ((n - 4, 2), (n - 4, 14), (n - 4, 2),
                 (n - 4, 3), (n - 4, 15), (0, 4), (0, 5)):
        yield 'replace', (((p, v),),)
        yield 'query', (0, n, 4)
        yield 'repeat', (p, 29, 4)
    yield 'repeat', (n - 1, MAX_COUNT)
    yield 'replace', (((n - 1, 0), (n - 1, 12)),)
    yield 'repeat', (n - 1, MAX_COUNT)


def verify(answer, truth, where):
    assert type(answer) is tuple and len(answer) == 2, where
    state, report = answer
    assert type(state) is int and type(report) is Opaque, where
    fields = report.value
    assert type(fields) is tuple and len(fields) == 6, where
    assert all(type(x) is type(y) for x, y in zip(fields, truth[1])), where
    assert (state, fields) == truth, (where, 'expected', truth, 'received', state, fields)


def exercise(base, make, operations, n, width):
    data = [(i * 7 + 3) % 19 for i in range(n)]
    items = tuple(Opaque(v) for v in data)
    original = tuple(data)
    identity = Opaque(EMPTY)
    args = (items, scan, join, identity)
    engines = (base(*args, width=width, states=CAP),
               make(base, *args, width=width, states=CAP))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (op, params) in enumerate(operations(n, width), 1):
        counts[op] += 1
        call = params
        if op == 'replace':
            edits, = params
            call = (tuple((i, Opaque(v)) for i, v in edits),)
            for i, v in edits:
                data[i] = v
        elif op != 'clear':
            truth = expected(data, op, *params)
        for label, engine in zip(('base', 'candidate'), engines):
            where = operations.__name__, step, label, op, params
            answer = getattr(engine, op)(*call)
            if op in ('replace', 'clear'):
                assert answer is None, where
            else:
                verify(answer, truth, where)
                if (op == 'query' and params[0] == params[1]) or (op == 'repeat' and not params[1]):
                    assert answer[1] is identity, where
                saved.append((answer, truth, where))
    assert tuple(x.value for x in items) == original
    print(operations.__name__, counts)
    return saved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load('original_interval', base_path).Interval
    make = load('checked_candidate', candidate_path).make
    saved = exercise(base, make, ordinary, 127, 19)
    saved.extend(exercise(base, make, adversarial, 172, 33))
    for reply, truth, where in saved:
        verify(reply, truth, where)
    print('Retained replies verified', len(saved))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
