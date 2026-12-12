"""Black-box checks against fresh, request-driven evaluation."""

from random import Random
import sys
import weakref

from candidate import make


def fresh(state, compute, requests):
    memo = {}
    read = state.__getitem__

    def ask(q):
        if q not in memo:
            memo[q] = compute(q, read, ask)
        return memo[q]

    try:
        return tuple(map(ask, requests))
    finally:
        ask = None


def same(a, b):
    return type(a) is type(b) and a == b


class Trial:
    def __init__(self, initial, count, compute):
        self.state = list(initial)
        self.compute = compute
        self.engine = make(initial, count, compute)
        self.frames = 0

    def step(self, edits, requests):
        before = edits.copy()
        for i, value in edits.items():
            self.state[i] = value
        expected = fresh(self.state, self.compute, requests)
        got = self.engine.apply(edits, requests)
        self.frames += 1
        if (type(got) is not tuple or len(got) != len(expected)
                or any(not same(a, b) for a, b in zip(got, expected))):
            raise AssertionError(f"incorrect reply on frame {self.frames}")
        if list(edits) != list(before) or any(not same(edits[i], v) for i, v in before.items()):
            raise AssertionError("engine mutated the edits")
        return got


def branches():
    def compute(q, read, ask):
        if q < 3:
            return read(q)
        if q == 3:
            return ask(ask(2))
        if q == 4:
            return ask(3) + read(3)
        return 100 * ask(4) + ask(3)

    t = Trial((7, 7, 0, 1), 6, compute)
    first = t.step({}, (5, 3, 5))
    t.step({2: 1}, (5,))  # A new branch with the same answer.
    edits = {1: 9}
    t.step(edits, ())
    edits.clear()
    edits[1] = 99
    t.step({}, (1, 5, 3, 0, 5))
    t.step({0: 14}, (5,))
    t.step({2: 0}, (5,))
    if first != (807, 7, 807):
        raise AssertionError("an old reply changed")
    return t.frames


def depth():
    def chain(q, read, ask):
        if not q:
            return read(0)
        value = read(q) + ask(q - 1) + read(q + 24)
        return value + ask(0) if q == 23 else value

    t = Trial((1,) * 48, 24, chain)
    for edits in ({}, {47: 9}, {0: 2}, {23: -41}):
        t.step(edits, (23, 22, 23))

    # Old branch edges can form an arbitrarily deep chain even though each
    # currently reachable path in this example has at most three calls.
    def shallow(q, read, ask):
        if q == 0:
            return read(0)
        if q & 1:
            return read((q + 1) // 2)
        return ask(q - 2) if ask(q - 1) else read(0)

    n = 1200
    u = Trial((7,) + (0,) * n, 2 * n + 1, shallow)
    for i in range(n, 0, -1):
        edits = {i: 1}
        if i < n:
            edits[i + 1] = 0
        u.step(edits, (2 * i,))
    u.step({1: 0, 0: 9}, (2 * n,))
    return t.frames + u.frames


def strict_types():
    def compute(q, read, ask):
        if q == 0:
            return read(0)
        if q == 1:
            return None
        x = ask(0)
        return 0 if x is None else 1 if type(x) is int else 2 if type(x) is str else 3

    t = Trial((None,), 3, compute)
    t.step({}, ())
    for value in (b"x", "x", "", b"", 0, None, 10**18, -(10**18), "\udfff", None):
        t.step({0: value}, (0, 1, 2, 2, 0))
        t.step({0: value}, (1, 2, 0))
    z = Trial((), 0, compute)
    z.step({}, ())
    u = Trial((), 12, lambda q, read, ask: ask(q - 1) if q else None)
    u.step({}, (11, 3, 0))
    return t.frames + z.frames + u.frames


def changes():
    # Pairs of different slots deliberately have the same low ten bits.
    def compute(q, read, ask):
        if q < 64:
            return read(q)
        if q < 128:
            return read(1024 + q - 64)
        if q < 256:
            k = q - 128
            return ask(k) + (ask(k ^ 1) if ask(k) & 1 else read(k % 64))
        return ask(q - 128) + ask(q - 256) + read(q % 64)

    t = Trial(tuple(range(1088)), 384, compute)
    all_ids = tuple(range(384))
    t.step({}, all_ids)
    for j in range(23):
        t.step({j + 1: -j}, (0, j + 1, 0))
    t.step({63: 1234}, ())
    t.step({1024 + 63: 333}, (383, 63, 127, 255, 383))

    # Enter sustained broad changes with a stable region, then edit the
    # stable region through empty requests. Continue past a full retrial.
    for j in range(66):
        t.step({i: 800 * j + i for i in range(32, 64)}, all_ids)
        if j in (4, 6, 40, 55):
            t.step({1025: 93 + j}, ())
            t.step({1: -5 - j}, ())
            t.step({}, (257, 321, 1, 65, 321))
    for j in range(12):
        t.step({0: j}, (256, 320, 0, 64, 128))
    return t.frames


def dormant():
    def compute(q, read, ask):
        if q < 12:
            return read(q)
        if q == 12:
            return read(1024)
        return ask(0) if ask(2) == 2 else ask(12)

    t = Trial(tuple(range(1025)), 14, compute)
    t.step({}, tuple(range(14)))
    for j in range(12):
        t.step({0: 2000 + j}, (1,) if j < 11 else (1, 12, 2, 3, 7))
    # A dormant parent, a previously stale child and a newly changed child
    # all need correct treatment when switching after several silent edits.
    for i in range(3, 6):
        t.step({i: 11 * i}, ())
    t.step({}, (1,))
    for i in range(6, 12):
        t.step({i: 11 * i}, ())
    t.step({}, (13, 0, 12, 3, 7, 2, 13))
    t.step({1024: b"x"}, ())
    t.step({}, (12, 0, 13))
    t.step({1024: "x"}, ())
    t.step({0: None}, ())
    t.step({}, (0, 13, 12))
    t.step({2: 222}, ())
    t.step({2: 333}, ())
    t.step({}, (2, 0, 13, 12, 3, 7, 2))
    return t.frames


def randomized(seed, frames):
    rng = Random(seed)
    n = 37

    def compute(q, read, ask):
        if q < n:
            return read(q)
        x = ask(q - n)
        k = (q // n - 1) * n + (q + x + read(q % n)) % n
        y = ask(k) if x & 2 else read((q + x) % n)
        return (x + y + ask(k) + read((q + y) % n)) % 10007

    t = Trial(tuple(range(n)), 6 * n, compute)
    edits = {}
    for j in range(frames):
        edits.clear()
        k = rng.choice((0, 1, 1, 2, 8, 28, n))
        for i in rng.sample(range(n), k):
            edits[i] = t.state[i] if j % 7 == 0 else rng.randrange(-500, 500)
        req = tuple(rng.choices(range(6 * n), k=rng.choice((0, 1, 9, 30, 70))))
        t.step(edits, req)
    t.step({}, tuple(reversed(range(6 * n))))
    return t.frames


def lifetime():
    class Opaque:
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("comparing the callback")

        def __call__(self, q, read, ask):
            return read(q) if q < 10 else ask(q - 10)

    callback = Opaque()
    handle = weakref.ref(callback)
    left = make(tuple(range(10)), 20, callback)
    right = make((99,) * 10, 20, callback)
    del callback
    requests = tuple(range(20))
    first = left.apply({}, requests)
    for i in range(3):
        left.apply(dict.fromkeys(range(10), i + 100), requests)
    if right.apply({}, (19, 9)) != (99, 99) or first != tuple(range(10)) * 2:
        raise AssertionError("cross-engine state")
    del left
    if right.apply({9: None}, (19, 19)) != (None, None):
        raise AssertionError("surviving engine lost its state")
    del right
    if sys.implementation.name == "cpython" and handle() is not None:
        raise AssertionError("retained a callback after dropping both engines")


if __name__ == "__main__":
    total = branches() + depth() + strict_types() + changes() + dormant()
    total += sum(randomized(seed, 240) for seed in (7, 154, 898))
    lifetime()
    print(f"OK. {total} differential frames plus engine isolation and lifetime checks.")
