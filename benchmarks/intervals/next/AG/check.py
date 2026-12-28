"""Run python3 -B check.py PATH_TO_INTERVAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ('content',)
    __hash__ = None

    def __init__(self, content):
        object.__setattr__(self, 'content', content)

    def __setattr__(self, key, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("comparison")

    __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __eq__


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Opaque(a.content + b.content)


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert pair[1] is None or type(pair[1]) is Opaque
    return pair[0], () if pair[1] is None else pair[1].content


def exercise(base, draw, n, width, states):
    def pick(limit):
        return int(draw() * limit)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, item in enumerate(piece, offset):
            if item.content:
                trace.append((i, state, item.content))
            state = (3 * state + i + item.content) % states
        return state, Opaque(tuple(trace)) if trace else None

    data = [Opaque(pick(5)) for _ in range(n)]
    params = tuple(data), scan, join, None
    actual = make(base, *params, width=width, states=states)
    control = base(*params, width=width, states=states)
    saved = []

    def verify(repeat, a, b, state):
        positions = (a,) * b if repeat else range(a, b)
        records = []
        q = state
        for i in positions:
            x = data[i].content
            if x:
                records.append((i, q, x))
            q = (q * 3 + i + x) % states
        expected = q, tuple(records)
        replies = []
        for engine in (actual, control):
            invoke = engine.repeat if repeat else engine.query
            answer = invoke(a, b, state)
            assert unpack(answer) == expected
            replies.append(answer)
            if not records:
                assert answer[1] is None
        if len(saved) < 24:
            saved.append((*replies, expected))

    def change(edits):
        assert actual.replace(edits) is None
        assert control.replace(edits) is None
        for i, x in edits:
            data[i] = x

    change(())
    verify(False, 0, n, 0)
    if n:
        for p in (0, 0, 0, n - 1, n // 2):
            change(((p, data[p]), (p, Opaque(0)), (p, Opaque(pick(5)))))
            verify(False, 0, n, 0)
        for i in range(12):
            verify(False, i % n, n, i % states)
            verify(True, i % n, 2 * i, i % states)
        if n >= 6 * width:
            assert actual.clear() is control.clear() is None
            mid = n // 2
            for edits in ((mid - 1, mid, mid + width), (mid,), (mid,),
                          (mid,), (mid - 1,), (mid + width,), (0, n - 1)):
                change(tuple((i, Opaque(pick(5))) for i in edits))
                verify(False, 0, n, 0)
                verify(False, 0, n, pick(states))
                verify(False, 2, n - 1, pick(states))
        for _ in range(150):
            op = pick(12)
            if op == 0:
                assert actual.clear() is control.clear() is None
            elif op < 4:
                change(tuple((pick(n), Opaque(pick(5))) for _ in range(pick(7))))
            elif op < 7:
                verify(True, pick(n), pick(90), pick(states))
            else:
                lo, hi = sorted((pick(n + 1), pick(n + 1)))
                if op == 7:
                    lo, hi = 0, n
                verify(False, lo, hi, pick(states))

    del actual, control
    for old, new, expected in saved:
        assert unpack(old) == unpack(new) == expected


def huge(base):
    # The incoming state advances on a five-state cycle. Compute totals
    # independently from complete cycles, including the absolute offset.
    def scan(piece, pos, q):
        total = 0
        for i, x in enumerate(piece, pos):
            total += i * x + q
            q = (q + 1) % 5
        return q, total

    items = (4, -9, 17)
    args = items, scan, int.__add__, 0
    engines = base(*args, states=5), make(base, *args, states=5)
    for x in (-9, 23, -17):
        for engine in engines:
            assert engine.replace(((1, 0), (1, x))) is None
        for n in (0, 1, 2, 17, 2**48 + 7, 2**63 - 1):
            cycles, tail = divmod(n, 5)
            for q in range(5):
                total = x * n + 10 * cycles + sum((q+i) % 5 for i in range(tail))
                for engine in engines:
                    got = engine.repeat(1, n, q)
                    assert type(got) is tuple and all(type(y) is int for y in got)
                    assert got == ((q + n) % 5, total)


def work(base, candidate, stride):
    n, width = 4099, 64
    data = list(range(n))
    visits = merges = 0

    def scan(piece, pos, state):
        nonlocal visits
        visits += len(piece)
        return state, sum(piece)

    def add(a, b):
        nonlocal merges
        merges += 1
        return a + b

    args = tuple(data), scan, add, 0
    engine = make(base, *args, width=width) if candidate else base(*args, width=width)
    for t in range(16):
        positions = range(0, 24 * stride, stride) if stride else (2050,)
        edits = tuple((pos, -t - 1) for pos in positions)
        for pos, value in edits:
            data[pos] = value
        engine.replace(edits)
        assert engine.query(0, n) == (0, sum(data))
    return visits, merges


def main(path):
    spec = spec_from_file_location('interval', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 1), (1, 8), (5, 1), (23, 4), (43, 6), (64, 8)):
            for states in (1, 5):
                exercise(base, rng.random, n, width, states)
    huge(base)
    for name, stride in (('point', 0), ('cluster', 64), ('spread', 128)):
        print(name, 'base and candidate (visits, joins)',
              work(base, False, stride), work(base, True, stride))
    print('OK')


if __name__ == '__main__':
    main(sys.argv[1])
