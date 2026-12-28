"""Run with python3 -B check.py path/to/interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("opaque comparison")

    __ne__ = __lt__ = __gt__ = __le__ = __ge__ = __eq__


def compose(a, b):
    # Affine maps applied left to right. Composition is order-sensitive.
    return Box((b[0] * a[0] % 97, (b[0] * a[1] + b[1]) % 97))


def plain(values, positions, state, states):
    m, b = 1, 0
    for i in positions:
        x = values[i][0]
        factor = (x + state) % 7 + 1
        m, b = m * factor % 97, (factor * b + i + x - state) % 97
        state = (state * 2 + x + i) % states
    return state, (m, b)


def unpack(answer):
    assert type(answer) is tuple and type(answer[0]) is int and type(answer[1]) is Box
    assert all(type(c) is int for c in answer[1])
    return answer[0], tuple(answer[1])


def exercise(base, n, width, states, seed):
    draw = Random(seed).random

    def choose(stop):
        return int(stop * draw())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is int
        acc = Box((1, 0))
        for i, item in enumerate(piece, offset):
            x = item[0]
            acc = compose(acc, Box(((x + state) % 7 + 1, i + x - state)))
            state = (2 * state + i + x) % states
        return state, acc

    data = [Box((choose(37),)) for _ in range(n)]
    args = tuple(data), scan, compose, Box((1, 0))
    a = make(base, *args, width=width, states=states)
    b = base(*args, width=width, states=states)
    saved = []

    def compare(fn, args, expected=None):
        got = getattr(a, fn)(*args)
        control = unpack(getattr(b, fn)(*args))
        assert unpack(got) == control
        if expected is not None:
            assert control == expected
        saved.append((got, control))

    def edit(changes):
        assert a.replace(changes) is b.replace(changes) is None
        for i, v in changes:
            data[i] = v

    def query(lo, hi, s):
        compare("query", (lo, hi, s), plain(data, range(lo, hi), s, states))

    edit(())
    query(0, n, 0)
    query(n, n, states - 1)
    if n:
        if states == 1:
            for i in range(3 * n):
                query(choose(n // 2), n - choose(n // 3), 0)
            assert a.clear() is b.clear() is None
        for s in range(states):
            for count in (0, 1, 5, 2, 31, 32, 33, 2**63 - 1, 101):
                i = n // 2
                expected = plain(data, [i] * count, s, states) if count < 200 else None
                compare("repeat", (i, count, s), expected)
        for _ in range(60):
            i = choose(n)
            edit(((i, Box((97,))), (i, Box((choose(33),)))))
            query(0, n, 0)
        edit(tuple((i, Box((i % 9,))) for i in range(n)))
        query(0, n, 0)
        for _ in range(320):
            kind = choose(10)
            s = choose(states)
            if kind < 2:
                edit(tuple((choose(n), Box((choose(40),))) for _ in range(choose(12))))
            elif kind == 2:
                assert a.clear() is b.clear() is None
            elif kind < 5:
                i, count = choose(n), choose(60)
                compare("repeat", (i, count, s), plain(data, [i] * count, s, states))
            else:
                x, y = sorted((choose(n + 1), choose(n + 1)))
                query(x, y, s)
                if kind == 5:
                    edit(((choose(n), Box((4,))),))
                    query(x, y, s)

    del a, b
    assert all(unpack(result) == old for result, old in saved)


def shared_cycles(base):
    # Several states feed the same loop. The first route starts before it.
    transitions = (1, 2, 3, 4, 1, 0, 6, 5)

    def scan(piece, offset, s):
        assert len(piece) == 1 and offset == 0
        return transitions[s], Box((2 + s, 3 - s))

    args = (Box(()),), scan, compose, Box((1, 0))
    a = make(base, *args, states=8)
    b = base(*args, states=8)
    for length in (3, 12, 2, 51, 9, 1111, 1, 0, 2**63 - 2, 2**63 - 1):
        for state in (7, 2, 6, 1, 0, 5, 3, 4):
            assert unpack(a.repeat(0, length, state)) == unpack(b.repeat(0, length, state))
    # Opaque None contributions and repeated cache retirement.
    def step(piece, offset, s):
        return (s + len(piece)) % 3, None

    c = make(base, (None,), step, lambda x, y: None, None, states=3)
    for length in range(8300):
        assert c.repeat(0, length) == (length % 3, None)


def tally(base, method, job):
    # Diagnostic counters are never read by a callback to compute its result.
    calls = [0, 0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        calls[1] += len(piece)
        return (state + len(piece)) % states, sum(piece)

    def join(a, b):
        calls[2] += 1
        return a + b

    states = 19 if job.startswith("cycle") else 1
    data = (1,) * 1024
    factory = base if method == "base" else lambda *a, **kw: make(base, *a, **kw)
    engine = factory(data, scan, join, 0, width=8, states=states)
    if job.startswith("cycle"):
        n = 2**63 - 1
        for s in range(1 if job == "cycle" else states):
            assert engine.repeat(9, n, s) == ((s + n) % states, n)
    elif job == "extend":
        for hi in range(257, 385):
            assert engine.query(0, hi) == (0, hi)
    elif job == "inward":
        for hi in range(1024, 511, -1):
            assert engine.query(0, hi) == (0, hi)
    else:
        assert engine.query(0, 1024) == (0, 1024)
        total = 1024
        for j in range(32):
            i = 377 if job == "local" else (377 + 347 * j) % 1024
            engine.replace(((i, j + 2),))
            total += 1 if job == "local" else j + 1
            assert engine.query(0, 1024) == (0, total)
    return tuple(calls)


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for params in ((0, 2, 1), (1, 9, 1), (31, 1, 7), (91, 5, 1), (117, 7, 6)):
            exercise(base, *params, seed)
    shared_cycles(base)
    for job in ("extend", "inward", "local", "scatter", "cycle", "cycle-all"):
        print(job, tally(base, "base", job), tally(base, "candidate", job))
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
