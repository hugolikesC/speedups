"""Differential and independent checks for the trusted interval interface."""

import importlib.util
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, name, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("opaque equality")

    def __lt__(self, other):
        raise AssertionError("opaque ordering")

    def __bool__(self):
        raise AssertionError("opaque truth test")

    def __repr__(self):
        raise AssertionError("opaque repr")


def load_base(path):
    spec = importlib.util.spec_from_file_location("local_interval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Interval


def append(a, b):
    return Opaque(a.value + b.value)


def scanner(modulus):
    def run(piece, offset, state):
        assert type(piece) is tuple and piece
        path = []
        for j, item in enumerate(piece, offset):
            path.append((j, state, item.value))
            state = (3 * state + item.value + j) % modulus
        return state, Opaque(tuple(path))
    return run


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == 2
    end, value = reply
    assert type(end) is int and end == expected[0]
    assert type(value) is Opaque and type(value.value) is tuple
    assert value.value == expected[1]
    for step in value.value:
        assert type(step) is tuple and all(type(i) is int for i in step)


def differential(base, seed, n, width, states):
    rng = Random(seed)
    data = [Opaque(rng.randrange(13)) for _ in range(n)]
    identity = Opaque(())
    scan = scanner(states)
    args = tuple(data), scan, append, identity
    first = make(base, *args, width=width, states=states)
    second = base(*args, width=width, states=states)
    independent = make(base, *args, width=width, states=states)
    saved = []

    def ask(lo, hi, state, repeated=False):
        pos = state
        trail = []
        indices = [lo] * hi if repeated else range(lo, hi)
        for i in indices:
            value = data[i].value
            trail.append((i, pos, value))
            pos = (3 * pos + value + i) % states
        expected = pos, tuple(trail)
        for view in (first, second):
            reply = view.repeat(lo, hi, state) if repeated else view.query(lo, hi, state)
            verify(reply, expected)
            if not trail:
                assert reply[1] is identity
            if view is first:
                saved.append((reply, expected))

    ask(0, n, 0)
    if n:
        ask(0, n, states - 1)
        ask(n - 1, 0, states - 1, True)
        for pos in range(0, n, max(1, n // 7)):
            ask(pos, n, pos % states)
        for count in (0, 1, 2, 5, 23, 65):
            ask(n // 2, count, count % states, True)

    for step in range(100):
        if step % 29 == 0:
            assert first.clear() is None and second.clear() is None
        if n and step % 4 == 0:
            where = rng.randrange(n)
            edits = [(where, data[where]), (where, Opaque(5))]
            if step % 16 == 0:
                edits.extend((i, Opaque(rng.randrange(13))) for i in range(n))
            edits.append((where, Opaque(step)))
            for view in (first, second):
                assert view.replace(tuple(edits)) is None
            for i, item in edits:
                data[i] = item
            ask(where, 9, 0, True)
            ask(0, n, 0)
        state = rng.randrange(states)
        if n and step % 3 == 1:
            ask(rng.randrange(n), rng.randrange(70), state, True)
        else:
            lo = rng.randrange(n + 1)
            hi = rng.randrange(lo, n + 1)
            ask(lo, hi, state)
            ask(lo, hi, state)
    assert first.replace(()) is None
    initial = scan(args[0], 0, 0) if n else (0, identity)
    verify(independent.query(0, n), (initial[0], initial[1].value))
    del first, second, independent
    for answer, expected in saved:
        verify(answer, expected)


def long_cycles(base):
    # Append sequences of state-dependent affine maps, in order.
    mod = 1009
    def join(a, b):
        return a[0] * b[0] % mod, (a[1] * b[0] + b[1]) % mod

    def scan(piece, offset, state):
        value = (1, 0)
        for i, transitions in enumerate(piece, offset):
            value = join(value, (state + 2, i + 3 * state))
            state = transitions[state]
        return state, value

    items = ((1, 2, 3, 4, 2, 3, 5, 7, 7), (2, 4, 5, 3, 1, 6, 0, 7, 1))
    args = items, scan, join, (1, 0)
    a = make(base, *args, width=1, states=9)
    b = base(*args, width=1, states=9)
    saved = []
    for index in (1, 0, 1):
        for state in (6, 0, 4, 1, 5, 2, 7, 8, 3):
            for count in (9, 8, 10, 0, 1, (1 << 63) - 1, 1 << 57, 43, 9):
                got = a.repeat(index, count, state)
                want = b.repeat(index, count, state)
                assert got == want and type(got) is tuple and type(got[1]) is tuple
                assert all(type(x) is int for x in (got[0], *got[1]))
                saved.append((got, want))
        edits = ((index, items[0]), (index, items[1 - index]))
        assert a.replace(edits) is None and b.replace(edits) is None
    a.clear()
    del a, b
    assert all(got == want for got, want in saved)


def shared_laps(base):
    # A full period visits each state once, regardless of starting point.
    def scan(piece, offset, state):
        total = 0
        for _ in piece:
            total += state
            state = (state + 1) % 31
        return state, total

    def join(a, b):
        return a + b

    args = (None,), scan, join, 0
    views = (make(base, *args, states=31), base(*args, states=31))
    count = 1 << 50
    laps, tail = divmod(count, 31)
    assert tail == 1
    for state in range(31):
        expected = (state + 1) % 31, laps * sum(range(31)) + state
        for view in views:
            assert view.repeat(0, count, state) == expected


def limits(base):
    # None is a valid contribution. True and 1 must remain distinguishable.
    def scan(piece, offset, state):
        for value in reversed(piece):
            if value is not None:
                return state, value
        return state, None

    def join(left, right):
        return left if right is None else right

    view = make(base, (None,) * 271, scan, join, None, width=3)
    for i in range(271):
        assert view.repeat(i, i + 1)[1] is None
        assert view.query(i, 271)[1] is None
        assert view.query(0, i)[1] is None
    view.replace(((7, 1),))
    assert type(view.query(0, 271)[1]) is int
    view.replace(((7, 1), (7, True)))
    assert view.repeat(7, (1 << 63) - 1)[1] is True
    for count in range(1, 140):
        assert view.repeat(7, count)[1] is True
    assert view.query(0, 271)[1] is True

    # Adverse: alternate distinct states at the same nodes, changing
    # the endpoint every time to defeat exact-answer caching.
    data = tuple(Opaque(i) for i in range(128))
    args = data, scanner(2), append, Opaque(())
    a = make(base, *args, states=2, width=4)
    b = base(*args, states=2, width=4)
    for i in range(32):
        expected = b.query(0, 128 - i, i % 2)
        verify(a.query(0, 128 - i, i % 2), (expected[0], expected[1].value))


def main(path):
    base = load_base(path)
    for seed in (1, 2):
        for n, width, states in ((0, 1, 1), (1, 7, 1), (15, 1, 5),
                                 (53, 6, 1), (107, 4, 7), (120, 5, 71)):
            differential(base, seed, n, width, states)
    long_cycles(base)
    shared_laps(base)
    limits(base)
    print("All interval and repetition checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
