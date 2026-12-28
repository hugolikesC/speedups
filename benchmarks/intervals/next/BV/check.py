"""Differential checks and callback counts. Pass the original interval.py path."""

import importlib.util
from random import Random
import sys

from candidate import make


class Box:
    """Unhashable, immutable items and ordered contributions."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def _forbidden(self, *args):
        raise AssertionError("opaque object was inspected")

    __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = __repr__ = _forbidden
    __iter__ = __getitem__ = __setattr__ = _forbidden


def _read(answer):
    assert type(answer) is tuple and len(answer) == 2
    q, log = answer
    assert type(q) is int and type(log) is Box and type(log.value) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row)
               for row in log.value)
    return q, log.value


def histories(base, seed, states, width, n):
    rng = Random(seed)
    draw = rng.randrange
    original = tuple(Box(draw(19)) for _ in range(n))
    live = list(original)
    zero = Box(())

    def scan(part, offset, q):
        assert type(part) is tuple and part
        out = []
        for i, item in enumerate(part, offset):
            out.append((q, i, item.value))
            q = (3 * q + i + item.value) % states
        return q, Box(tuple(out))

    def join(a, b):
        return Box(a.value + b.value)

    args = original, scan, join, zero
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    untouched = make(base, *args, width=width, states=states)
    saved = []

    def test(method, left, right, state):
        indexes = range(left, right) if method == "query" else [left] * right
        expected, q = [], state
        for i in indexes:
            x = live[i].value
            expected.append((q, i, x))
            q = (3 * q + i + x) % states
        for engine in engines:
            reply = getattr(engine, method)(left, right, state)
            assert _read(reply) == (q, tuple(expected))
            if not expected:
                assert reply[1] is zero
        if len(saved) < 8 or draw(80) == 0:
            saved.append((reply, _read(reply)))

    def edit(changes):
        for engine in engines:
            assert engine.replace(changes) is None
        for index, value in changes:
            live[index] = value

    test("query", 0, n, 0)
    if n:
        test("repeat", n - 1, 27, states - 1)
    for i in range(n + 1):
        for j in range(i, n + 1):
            test("query", i, j, draw(states))
    if n:
        edit(((n - 1, Box(20)), (0, Box(21)), (0, Box(22))))
        edit(((n - 1, Box(33)), (n // 2, Box(44))))
        test("query", 0, n, 0)
        test("repeat", n - 1, 27, states - 1)
        for _ in range(170):
            op = draw(12)
            if op < 3:
                edit(tuple((draw(n), Box(draw(30))) for _ in range(draw(10))))
            elif op == 3:
                for engine in engines:
                    assert engine.clear() is None
            elif op < 7:
                test("repeat", draw(n), draw(90), draw(states))
            else:
                i, j = sorted((draw(n + 1), draw(n + 1)))
                test("query", i, j, draw(states))
                test("query", 0, n, draw(states))
    edit(())
    if n:
        assert _read(untouched.query(0, n)) == _read(scan(original, 0, 0))
    engine = None
    del engines, untouched
    assert all(_read(reply) == old for reply, old in saved)


def huge(base):
    # (first, last, number of descents, exact signed sum) is order sensitive.
    def join(a, b):
        if a is None:
            return b
        if b is None:
            return a
        return a[0], b[1], a[2] + b[2] + (a[1] > b[0]), a[3] + b[3]

    def scan(part, offset, q):
        acc = None
        for i, tail in enumerate(part, offset):
            x = (q - 4) * (1 << 70) + i
            acc = join(acc, (q, q, 0, x))
            q = q + 1 if q < 10 else tail
        return q, acc

    items = (0, 4, 10, 9)
    args = items, scan, join, None
    old = base(*args, states=11, width=1)
    new = make(base, *args, states=11, width=1)
    for i, tail in enumerate(items):
        for start in (0, 3, 10):
            for n in (0, 1, 11, 7, 13, 2**39, 2**61 + 19, 2**63 - 1):
                # Independent doubling of the entire finite transition table.
                step = [scan((tail,), i, q) for q in range(11)]
                left, q, value = n, start, None
                while left:
                    if left & 1:
                        q, part = step[q]
                        value = join(value, part)
                    left >>= 1
                    step = [(step[t][0], join(v, step[t][1])) for t, v in step]
                for engine in (new, old):
                    answer = engine.repeat(i, n, start)
                    assert answer == (q, value) and type(answer[0]) is int
                    assert value is None or all(type(x) is int for x in answer[1])
    for engine in (new, old):
        assert engine.replace(((0, 10), (0, 3))) is None
    assert new.repeat(0, 2**63 - 1) == old.repeat(0, 2**63 - 1)


def padding(base):
    # None is both a real leaf result and the identity. There is a clipped
    # last leaf and a chain of missing right siblings.
    def first(piece, offset, state):
        return 0, next((v for v in piece if v is not None), None)

    def choose(a, b):
        return b if a is None else a

    x = make(base, (None,) * 49, first, choose, None, width=3)
    for i in range(12):
        assert x.query(i, 49) == (0, None)
    marker = Box(17)
    x.replace(((48, marker),))
    assert x.query(0, 49)[1] is marker
    x.replace(((48, None),))
    assert x.query(0, 49) == (0, None)


def turnover(base):
    def step(piece, offset, q):
        assert len(piece) == 1
        return (q + 1) % 17, piece[0] + q + offset

    items = tuple(range(16))
    x = make(base, items, step, lambda a, b: a + b, 0, states=17)
    for _ in range(2):
        for q in range(17):
            for i in range(len(items)):
                total = sum(2 * i + (q + j) % 17 for j in range(48))
                assert x.repeat(i, 48, q) == ((q + 48) % 17, total)


def counts(base):
    def run(factory, mode):
        log = [0, 0, 0]

        def scan(part, offset, q):
            log[0] += 1
            log[1] += len(part)
            if mode == "edits":
                return 0, part[0]
            if mode == "cycle":
                total = 0
                for _ in part:
                    total += q
                    q = (q + 1) % 127
                return q, total
            return q, sum(part)

        def join(a, b):
            log[2] += 1
            if mode == "edits":
                return b if a is None else a
            return a + b

        states = {"cycle": 127, "states": 3}.get(mode, 1)
        n = 1 if mode == "cycle" else 4096
        items = tuple(range(n))
        x = factory(items, scan, join, None if mode == "edits" else 0,
                    width=16, states=states)
        if mode == "cycle":
            answers = [x.repeat(0, 2**63 - 1)]
        elif mode == "edits":
            answers = [x.query(0, n)]
            for j in range(1, 65):
                x.replace(((j * 16 + 1, -j), (j * 16 + 2, -j)))
                answers.append(x.query(0, n))
        elif mode == "states":
            answers = [x.query(i, n - i, i % 3) for i in range(36)]
        elif mode == "local":
            answers = [x.query(i, i + 256) for i in range(20)]
        else:
            answers = [x.query(16 * i, n - 16 * j)
                       for i in range(24) for j in range(24)]
        return answers, tuple(log)

    print("case, requests, baseline and candidate (scans, input positions, joins)")
    for mode in ("ranges", "edits", "cycle", "states", "local"):
        before, a = run(base, mode)
        after, b = run(lambda *args, **kw: make(base, *args, **kw), mode)
        assert before == after
        print(mode, len(after), a, b)


def main(path):
    spec = importlib.util.spec_from_file_location("trusted_interval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states, width, n in ((1, 1, 0), (1, 4, 1), (1, 1, 25),
                                 (1, 3, 43), (1, 7, 33), (7, 3, 23)):
            histories(base, seed, states, width, n)
    huge(base)
    padding(base)
    turnover(base)
    counts(base)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
