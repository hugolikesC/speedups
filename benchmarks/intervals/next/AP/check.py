"""Check ordered reductions, mutations and callback counts without timing."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Immutable, unhashable data with no usable value comparison."""

    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def __setattr__(self, *args):
        raise AssertionError('mutation')

    def __eq__(self, other):
        raise AssertionError('comparison')

    def __bool__(self):
        raise AssertionError('truth test')


def concat(a, b):
    return Box(a.value + b.value)


def differential(base, seed):
    rng = Random(seed)
    for n, width, states in ((0, 1, 1), (17, 3, 5), (77, 8, 1),
                             (197, 9, 1), (181, 21, 7)):
        data = [Box(rng.randrange(-10, 11)) for _ in range(n)]
        empty = Box(())

        def scan(piece, offset, s):
            assert type(piece) is tuple and piece
            trace = []
            for i, item in enumerate(piece, offset):
                trace.append((i, item.value, s))
                s = (3*s + item.value + i) % states
            return s, Box(tuple(trace))

        spec = tuple(data), scan, concat, empty
        engine = make(base, *spec, width=width, states=states)
        control = base(*spec, width=width, states=states)
        saved = []
        for tick in range(260):
            if tick in (90, 180):
                assert engine.clear() is control.clear() is None
            if tick % 13 == 0:
                edits = ()
                if n:
                    pos = rng.randrange(n)
                    edits = ((pos, Box(80)), (pos, Box(-tick)), (0, data[0]))
                    for i, item in edits:
                        data[i] = item
                assert engine.replace(edits) is control.replace(edits) is None
            state = rng.randrange(states)
            if n and tick % 4 == 0:
                i, count = rng.randrange(n), rng.randrange(100)
                want = (state, empty)
                for _ in range(count):
                    out, value = scan((data[i],), i, want[0])
                    want = out, concat(want[1], value)
                got = engine.repeat(i, count, state)
                old = control.repeat(i, count, state)
            else:
                lo, hi = sorted((rng.randrange(n+1), rng.randrange(n+1)))
                if tick % 5 == 0:
                    lo, hi = 0, n
                want = scan(tuple(data[lo:hi]), lo, state) if hi > lo else (state, empty)
                got = engine.query(lo, hi, state)
                old = control.query(lo, hi, state)
            for answer in (got, old):
                assert type(answer) is tuple and type(answer[0]) is int
                assert type(answer[1]) is Box and answer[0] == want[0]
                assert answer[1].value == want[1].value
                if not want[1].value:
                    assert answer[1] is empty
            saved.append((got, want))
        del engine, control
        assert all(p[0] == q[0] and p[1].value == q[1].value for p, q in saved)


def crossing(base):
    # Exercise a clipped last tile, moved hot region, skipped edits, dense
    # invalidation, opaque None contributions and a nonzero left endpoint.
    data = [Box(i) for i in range(97)]

    def scan(piece, lo, state):
        return state, Box(tuple((i, x.value) for i, x in enumerate(piece, lo)))

    e = make(base, tuple(data), scan, concat, Box(()), width=8)
    saved = []
    for pos in (None, 14, 16, 12, 12, 91, 92, 95, 96, 35, 37, 3, 4, 4):
        if pos is not None:
            prev = data[pos]
            data[pos] = Box(-prev.value-1)
            edits = ((pos, Box(-1000)), (pos, data[pos]), (0, data[0]))
            assert e.replace(edits) is None
        result = e.query(3, 96)
        expected = scan(data[3:96], 3, 0)[1].value
        assert result[1].value == expected
        saved.append((result[1], expected))
    for pos in range(0, 97, 4):
        data[pos] = Box(-pos)
        e.replace(((pos, data[pos]),))
    assert e.query(3, 96)[1].value == scan(data[3:96], 3, 0)[1].value
    e.clear()
    assert all(result.value == expected for result, expected in saved)

    null = make(base, tuple(data), lambda p, i, s: (s, None),
                lambda a, b: None, None, width=8)
    for i in range(1200):
        lo = i % 31
        assert null.query(lo, 48 + i % 49) == (0, None)
    assert null.repeat(3, 2**62) == (0, None)


# Ordered summaries are length, sum, and sum weighted by zero-based position.
def combine(x, y):
    return x[0]+y[0], x[1]+y[1], x[2]+y[2]+x[0]*y[1]


def work(base, mode, title, n, width, states, ops):
    counts = [0, 0, 0]

    def scan(piece, offset, s):
        assert type(piece) is tuple and piece
        counts[0] += len(piece)
        counts[1] += 1
        total = moment = 0
        for i, x in enumerate(piece):
            v = (offset + i + 1) * x + s
            total += v
            moment += i * v
            s = (s + 1) % states
        return s, (len(piece), total, moment)

    def join(a, b):
        counts[2] += 1
        return combine(a, b)

    args = tuple(range(n)), scan, join, (0, 0, 0)
    if mode == 'candidate':
        e = make(base, *args, width=width, states=states)
    else:
        e = base(*args, width=width, states=states)
    results = []
    for op, args in ops:
        results.append(getattr(e, op)(*args))
    del e
    print(title, mode, *counts)
    return results


def studies(base):
    print('case method scanned-items scans joins')
    updates = [('query', (0, 4096))]
    for t in range(64):
        updates += [('replace', (((1930 + t % 23, -t),),)), ('query', (0, 4096))]
    ranges = [('query', (64*(j % 32), 8192 - 64*(j // 32))) for j in range(256)]
    laps = [('repeat', (1, (1 << 63)-1, s)) for s in range(23)]
    anchored = [('query', (0, 2048 - j, 0)) for j in range(32)]
    adverse = [('query', (3*j, 1920 + 3*j, 0)) for j in range(32)]
    for name, n, width, states, ops in (
            ('local', 4096, 64, 1, updates), ('ranges', 8192, 64, 1, ranges),
            ('cycle', 3, 64, 23, laps), ('stateful', 2048, 64, 3, anchored),
            ('moving', 2048, 64, 3, adverse)):
        want = work(base, 'original', name, n, width, states, ops)
        assert work(base, 'candidate', name, n, width, states, ops) == want


def large(base):
    # Several transient paths feed one cycle. Other starts have fixed points.
    nxt = (3, 5, 1, 4, 5, 6, 7, 4, 8, 9)
    identity = (0, 0, 0)

    def scan(piece, offset, state):
        answer = identity
        for i, item in enumerate(piece, offset):
            answer = combine(answer, (1, state + item + i, 0))
            state = nxt[state]
        return state, answer

    def exact(state, count, delta):
        # Independent full-state repeated squaring.
        steps = [(s, (1, i + delta, 0)) for i, s in enumerate(nxt)]
        total = identity
        while count:
            if count & 1:
                state, v = steps[state]
                total = combine(total, v)
            count >>= 1
            steps = [(steps[s][0], combine(v, steps[s][1])) for s, v in steps]
        return state, total

    e = make(base, (7, 2, 3), scan, combine, identity, states=len(nxt))
    for delta in (2, -4, 12):
        assert e.replace(((1, 99), (1, delta))) is None
        for initial in range(len(nxt)):
            for count in ((1 << 63)-1, 10**14 + 17, 0, 1, 3, 5, 6, 20):
                assert e.repeat(1, count, initial) == exact(initial, count, delta+1)
        assert e.repeat(0, 100, 0) == exact(0, 100, 7)
        assert e.query(0, 3, 4) == scan((7, delta, 3), 0, 4)


def main(path):
    spec = spec_from_file_location('interval_control', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        differential(base, seed)
    crossing(base)
    large(base)
    studies(base)
    print('All checks passed.')


if __name__ == '__main__':
    main(sys.argv[1])
