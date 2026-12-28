"""Run with the path of the reviewed interval.py as the only argument."""

import importlib.util
from random import Random
import sys

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def reject(self, *args):
        raise AssertionError("opaque object used outside callbacks")

    __eq__ = __ne__ = __lt__ = __bool__ = __iter__ = __setattr__ = reject


class Scan:
    __hash__ = None

    def __init__(self, states):
        self.states = states

    def __call__(self, data, offset, state):
        assert type(data) is tuple and data
        out = []
        for i, item in enumerate(data, offset):
            out.append((state, i, item.value))
            state = (3*state + i + item.value) % self.states
        return state, Box(tuple(out))


def concat(a, b):
    return Box(a.value + b.value)


def mixed(base, seed, width, n, states):
    rng = Random(seed)
    draw = rng.randrange
    items = [Box(draw(11)) for _ in range(n)]
    identity = Box(())
    args = (tuple(items), Scan(states), concat, identity)
    x = make(base, *args, width=width, states=states)
    y = base(*args, width=width, states=states)
    saved = []

    def verify(answer, expected):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is int and answer[0] == expected[0]
        assert type(answer[1]) is Box and answer[1].value == expected[1]

    def visit(seq, state, method, args):
        output = []
        initial = state
        for index in seq:
            v = items[index].value
            output.append((state, index, v))
            state = (v + index + 3*state) % states
        expected = state, tuple(output)
        for obj in (x, y):
            answer = getattr(obj, method)(*args, initial)
            verify(answer, expected)
            saved.append((answer, expected))

    def update(edits):
        for obj in (x, y):
            assert obj.replace(edits) is None
        for index, value in edits:
            items[index] = value

    update(())
    for lo in range(min(n+1, 6)):
        for hi in range(n, max(lo-1, n-8), -1):
            visit(range(lo, hi), 0, "query", (lo, hi))
    for t in range(180):
        state = draw(states)
        if t % 47 == 46:
            assert x.clear() is None and y.clear() is None
        if n and t % 11 == 0:
            pos = draw(n)
            update(((pos, items[pos]), (pos, Box(5)), (pos, Box(draw(9)))))
        if n and t % 37 == 19:
            update(tuple((draw(n), Box(draw(17))) for _ in range(n)))
        if n and t % 3 == 1:
            pos = 0 if t % 2 else draw(n)
            count = draw(57)
            visit([pos]*count, state, "repeat", (pos, count))
        else:
            lo, hi = (0, n) if t % 5 == 0 else sorted((draw(n+1), draw(n+1)))
            visit(range(lo, hi), state, "query", (lo, hi))
    del x, y
    for answer, expected in saved:
        verify(answer, expected)


def moments(base):
    # A two-step transient, then a three-state cycle. A moment depends on order.
    def scan(items, offset, state):
        total = moment = 0
        for j, v in enumerate(items):
            term = v + 3*(offset+j) + state
            total += term
            moment += j*term
            state = 2 if state == 4 else state + 1
        return state, (len(items), total, moment)

    def join(a, b):
        return a[0]+b[0], a[1]+b[1], a[2]+b[2]+a[0]*b[1]

    def closed(v, count):
        total = moment = 0
        for j in range(5):
            m = int(j < count) if j < 2 else max(0, (count+2-j)//3)
            total += m*(v+3+j)
            moment += (v+3+j)*(j*m + 3*m*(m-1)//2)
        end = 2 + (count-2) % 3 if count >= 2 else count
        return end, (count, total, moment)

    args = ((0, -8), scan, join, (0, 0, 0))
    engines = (base(*args, states=5), make(base, *args, states=5))
    for v in (-8, 11):
        for obj in engines:
            assert obj.replace(((1, v+1), (1, v))) is None
            for count in (0, 1, 2, 3, 4, 5, 2**63-1, 6, 10**12, 10**12,
                          10**12+1, 10**12+4, 10**12+21, 2**51+5):
                assert obj.repeat(1, count) == closed(v, count)


def focused(base):
    # Switch between local edits, shifted ranges, dense turnover and clear.
    for warm in (False, True):
        raw = [Box(i) for i in range(73)]
        obj = make(base, tuple(raw), Scan(1), concat, Box(()), width=5)

        def compare(a, b):
            q, summary = obj.query(a, b)
            assert q == 0
            assert summary.value == tuple((0, i, raw[i].value) for i in range(a, b))

        if warm:
            compare(1, 68)
            compare(0, 73)
        for center in (35, 70, 0, 25, 35):
            for delta in (0, 1, 2, 0, 1):
                p = center + delta
                raw[p] = Box(-raw[p].value - 1)
                obj.replace(((p, Box(7)), (p, raw[p])))
                compare(0, 73)
                compare(20, 22)
                compare(0, 73)
            compare(8, 65)
            if center == 0:
                obj.clear()
        raw[:] = reversed(raw)
        obj.replace(tuple(enumerate(raw)))
        compare(0, 73)


def missing(base):
    def scan(items, offset, state):
        return state ^ (len(items) % 2), None

    obj = make(base, (None,)*77, scan, lambda a, b: None, None, width=3, states=2)
    assert obj.query(0, 0, 1) == (1, None)
    for n in range(76, 0, -1):
        assert obj.query(1, n+1, 1) == (1 ^ (n % 2), None)
    assert obj.repeat(8, 2**63-1) == (1, None)


def counts(base, original, pattern):
    calls = visits = joins = 0

    def scan(items, offset, state):
        nonlocal calls, visits
        calls += 1
        visits += len(items)
        return state, sum(items)

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    items = tuple(range(4096))
    init = base if original else lambda *a, **kw: make(base, *a, **kw)
    obj = init(items, scan, join, 0, width=8)
    if pattern == "relocate":
        for hi in (512, 504):
            assert obj.query(0, hi) == (0, sum(items[:hi]))
        calls = visits = joins = 0
        spans = [(512+256*i, 768+256*i) for i in range(12)]
    elif pattern == "sparse":
        spans = [(0, len(items))] * 24
    else:
        spans = [(1024*(i%3) + i, 1024*(i%3) + i + 512) for i in range(24)]
    for j, (a, b) in enumerate(spans):
        if pattern == "sparse":
            obj.replace(((5, -j),))
            expected = sum(items) - 5 - j
        else:
            expected = sum(items[a:b])
        assert obj.query(a, b) == (0, expected)
    return calls, visits, joins


def cycle_counts(base, original):
    calls = joins = 0

    def step(items, offset, state):
        nonlocal calls
        calls += 1
        assert len(items) == 1 and offset == 0
        return (state + 1) % 61, 1

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    init = base if original else lambda *a, **kw: make(base, *a, **kw)
    obj = init((0,), step, join, 0, states=61)
    n = 2**63 - 1
    assert obj.repeat(0, n) == (n % 61, n)
    return calls, calls, joins


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for w, n, s in ((1, 0, 1), (8, 1, 3), (1, 17, 1), (3, 31, 7), (4, 69, 2),
                        (5, 128, 19), (6, 23, 5), (101, 29, 23)):
            mixed(base, seed, w, n, s)
    moments(base)
    focused(base)
    missing(base)
    print("case, original and candidate (scan calls, visited items, joins)")
    for pattern in ("relocate", "sparse", "interleave"):
        print(pattern, counts(base, True, pattern), counts(base, False, pattern))
    print("cycle", cycle_counts(base, True), cycle_counts(base, False))
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
