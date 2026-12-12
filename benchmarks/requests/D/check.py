"""Exact differential and lifecycle checks for the public query interface."""

import sys
import weakref
from random import Random

if __package__:
    from .candidate import make
else:
    from candidate import make


class Replay(dict):
    """One fresh memo per frame, with no cross-frame invalidation logic."""

    def __init__(self, compute, state):
        self.compute = compute
        self.read = state.__getitem__

    def __missing__(self, q):
        result = self.compute(q, self.read, self.__getitem__)
        self[q] = result
        return result


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (a, b) in enumerate(zip(actual, expected)):
        if type(a) is not type(b) or a != b:
            raise AssertionError((i, a, b))


def compare(initial, count, compute, frames):
    engine = make(initial, count, compute)
    state = list(initial)
    edits = {}
    saved = []
    for replacements, requests in frames:
        edits.clear()
        edits.update(replacements)
        for index, value in replacements.items():
            state[index] = value
        oracle = Replay(compute, state)
        expected = tuple(oracle[q] for q in requests)
        actual = engine.apply(edits, requests)
        assert tuple(edits.keys()) == tuple(replacements.keys())
        same(tuple(edits.values()), tuple(replacements.values()))
        edits.clear()
        same(actual, expected)
        saved.append((actual, expected))
    for actual, expected in saved:
        same(actual, expected)
    return [actual for actual, _ in saved]


class Choice:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("the engine compared callbacks")

    def __call__(self, q, read, ask):
        if q < 2:
            return read(q + 1)
        if q == 2:
            return read(0)
        if q == 3:
            return ask(ask(2))
        if q == 4:
            return ask(3)
        if q == 5:
            return read(3)
        return ask(4) if ask(4) is not None else ask(5)


def basics():
    def example(q, read, ask):
        if q == 0:
            return read(0) * 2
        if q == 1:
            return read(1) + 1
        return ask(read(2))

    frames = [({}, (2,)), ({0: 6}, ()), ({2: 1}, (2, 0, 2)), ({2: 0}, (2,))]
    assert compare((2, 7, 0), 3, example, frames) == [(4,), (), (8, 12, 8), (12,)]
    def const(q, read, ask):
        return None if q == 0 else b"fixed"

    compare((), 0, const, [({}, ()), ({}, ())])
    compare((), 2, const, [({}, ()), ({}, (0, 1, 1, 0)), ({}, (1,))])

    def diamond(q, read, ask):
        if q == 0:
            return read(1)
        if q == 1:
            return ask(0) + read(2)
        return ask(0) + (ask(1) if read(0) == 0 else 0)

    frames = [({2: 7}, (2, 2, 0)), ({0: 1}, (2,)), ({1: 9}, (2,)),
              ({2: 2}, ()), ({0: 0}, (2, 1, 2))]
    got = compare((0, 4, 6) + (None,) * 40, 3, diamond, frames)
    assert got == [(15, 15, 4), (4,), (9,), (), (20, 11, 20)]


def hidden():
    # The first branch switch returns the old scalar but changes every
    # ancestor's footprint. Both child answers have been cached already.
    high = 10**40
    initial = (0, 7, 7, b"f") + (None,) * 48
    frames = [({}, (0, 1, 2, 3, 4, 5, high, high)), ({0: 1}, (high,)),
              ({2: 8}, (high, 3)), ({3: b"hidden", 1: 9}, ()),
              ({2: None}, (high, 4, high, 5)), ({0: 0, 1: b"hidden"}, (high,)),
              ({1: "hidden"}, (high, 5, high))]
    answers = compare(initial, high + 1, Choice(), frames)
    same(answers[4], (b"hidden", None, b"hidden", b"hidden"))
    same(answers[-1], ("hidden", b"hidden", "hidden"))

    # Leave a stale answer and a valid answer dormant across many edits.
    frames = [({}, (0, 1, 2, 3, 4, 5)), ({1: None}, ())]
    frames.extend(({3: n}, (5, 5)) for n in range(175))
    frames.extend([({0: 1}, (4, 0, 1)), ({2: -10**18}, (4,)), ({1: 10**18}, (0,))])
    compare(initial, 6, Choice(), frames)


def depth_and_buckets():
    def deep(q, read, ask):
        if q == 0:
            return read(0)
        first = ask(q - 1)
        return first if first is None else ask(q - 1)

    compare((1,), 24, deep, [({}, (23,)), ({0: b"z"}, (23, 6)), ({0: "z"}, (23,)),
                             ({0: None}, ()), ({}, (23, 0)), ({0: 1}, (23,))])

    def shallow(q, read, ask):
        return ask(q - 1) if q and read(q) else q

    # Retired routes could form a long chain, but live paths have depth two.
    n = 1400
    stream = make((0,) * n, n, shallow)
    for q in range(n - 1, 0, -1):
        edits = {q: 1}
        if q + 1 < n:
            edits[q + 1] = 0
        same(stream.apply(edits, (q,)), (q - 1,))
    same(stream.apply({1: 0}, (n - 1,)), (n - 1,))
    compare((0,) * 2050, 3, lambda q, read, ask: read(1024 * q),
            [({}, (2, 1, 0)), ({0: "a"}, (1,)), ({1024: b"a"}, ()),
             ({2048: 7}, (0, 2, 1, 0))])


def mixed(seed):
    rng = Random(seed)
    kinds = (None, "", b"", "abc", b"abc", -10**18, 10**18, -3, 0, 7)
    width = 40
    count = width * 7

    def rank(x):
        return x if type(x) is int else (0 if x is None else len(x))

    def query(q, read, ask):
        if q < width:
            return read(q)
        lower = (q // width - 1) * width
        a = ask(q - width)
        b = read((q + rank(a)) % width)
        offset = rank(b) % width
        c = ask(lower + offset)
        return c if rank(a) % 2 else ask(lower + (q + rank(c)) % width)

    initial = tuple(rng.choice(kinds) for _ in range(width))
    frames = []
    for step in range(180):
        phase = step % 18
        if phase < 5:
            edits = {i: (i + step) % 997 for i in range(width)}
        else:
            size = rng.choice((0, 1, 1, 2, 3, 8))
            edits = {i: rng.choice(kinds) for i in rng.sample(range(width), size)}
        requests = () if phase in (5, 6, 12) else tuple(rng.choices(range(count), k=55))
        frames.append((edits, requests))
    compare(initial, count, query, frames)


def reuse():
    # Instrument a deterministic calculation. The log never affects an answer.
    visits = []

    def query(q, read, ask):
        visits.append(q)
        if q < 64:
            return read(q)
        if q < 128:
            return 3 * ask(q - 64) + 1
        return ask(q - 64) + ask(64 + (q + 1) % 64)

    engine = make((0,) * 64, 192, query)
    roots = tuple(range(128, 192))
    same(engine.apply({}, roots), (2,) * 64)
    assert sorted(visits) == list(range(192))
    visits.clear()
    same(engine.apply({31: 5}, ()), ())
    assert not visits
    expected = (2,) * 30 + (17, 17) + (2,) * 32
    same(engine.apply({}, roots), expected)
    assert sorted(visits) == [31, 95, 158, 159]
    visits.clear()
    same(engine.apply({31: 5}, roots), expected)
    assert not visits


def lifecycle():
    fn = Choice()
    ref = weakref.ref(fn)
    a = make((0, 11, 12, None), 7, fn)
    b = make((1, 21, 22, None), 7, fn)
    same(a.apply({}, (6,)), (11,))
    same(b.apply({}, (6,)), (22,))
    same(a.apply({1: "new"}, (6,)), ("new",))
    same(b.apply({}, (6,)), (22,))
    del fn, a, b
    if sys.implementation.name == "cpython":
        assert ref() is None, "a callback is still held after dropping both engines"


if __name__ == "__main__":
    basics()
    hidden()
    depth_and_buckets()
    mixed(1)
    mixed(2)
    reuse()
    lifecycle()
    print("Passed exact replay, changing paths, sparse IDs, depth, dense edits and release.")
