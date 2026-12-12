"""Differential tests for conditional questions, invalidation and object lifetime."""

import gc
import sys
import weakref
from itertools import permutations, product
from random import Random

from candidate import make


def typed(value):
    return type(value), value


class Replay:
    """Recompute from scratch. Track transitive input sets to predict cache hits."""

    def __init__(self, initial, compute):
        self.data = list(initial)
        self.compute = compute
        self.live = {}

    def apply(self, edits, requests):
        changed = {i for i, v in edits.items() if typed(self.data[i]) != typed(v)}
        for i, v in edits.items():
            self.data[i] = v
        self.live = {
            q: record for q, record in self.live.items() if changed.isdisjoint(record[0])
        }
        self.answers, self.calls = {}, []
        return tuple(self.solve(q) for q in requests)

    def solve(self, q):
        if q in self.answers:
            return self.answers[q]
        if q not in self.live:
            self.calls.append(q)
        inputs, direct = set(), set()

        def read(i):
            inputs.add(i)
            direct.add(i)
            return self.data[i]

        def ask(p):
            value = self.solve(p)
            inputs.update(self.live[p][0])
            direct.add(len(self.data) + p)
            return value

        result = self.compute(q, read, ask)
        self.answers[q] = result
        self.live[q] = inputs, direct
        return result


class Log:
    """An opaque, unhashable callable with a diagnostic entry trace."""
    __hash__ = None

    def __init__(self, fn):
        self.fn = fn
        self.calls = []

    def __eq__(self, other):
        raise AssertionError("compared callbacks")

    def __call__(self, q, read, ask):
        self.calls.append(q)
        return self.fn(q, read, ask)


def audit_index(engine, live):
    # Implementation-specific checks in both directions after every frame.
    assert engine._active is None and engine.keys() == live.keys()
    for q, links in enumerate(engine._links):
        if q not in live:
            assert links is None
            continue
        assert links.keys() == live[q][1]
        for source, pos in links.items():
            assert engine._users[source][pos] == q
            if source >= engine._base:
                p = source - engine._base
                assert p < q and p in live
    for source, users in enumerate(engine._users):
        for pos, q in enumerate(users or ()):
            assert engine._links[q][source] == pos


def exercise(initial, count, compute, frames):
    oracle = Replay(initial, compute)
    callback = Log(compute)
    engine = make(initial, count, callback)
    assert not callback.calls
    saved, edits = [], {}
    observed = full = 0
    for step, (changes, requests) in enumerate(frames):
        edits.clear()
        edits.update(changes)
        expected = oracle.apply(changes, requests)
        actual = engine.apply(edits, requests)
        assert type(actual) is tuple
        assert tuple(map(typed, actual)) == tuple(map(typed, expected)), step
        assert callback.calls == oracle.calls, (step, callback.calls, oracle.calls)
        observed += len(callback.calls)
        full += len(oracle.answers)
        assert tuple(edits.items()) == tuple(changes.items())
        edits.clear()
        audit_index(engine, oracle.live)
        saved.append((actual, expected))
        callback.calls.clear()
    assert all(out == want for out, want in saved)
    return [out for out, _ in saved], (observed, full)


def branch(q, read, ask):
    if q < 2:
        return read(q)
    if q == 2:
        return ask(read(2))
    if q == 3:
        return ask(2) + ask(2)
    return ask(3) + ask(2)


def edges():
    exercise((), 0, branch, [({}, ())])
    exercise((None,), 0, branch, [({0: 4}, ()), ({0: None}, ())])
    exercise((), 1, lambda q, read, ask: None, [({}, (0, 0)), ({}, (0,))])
    # Switching to an equal branch must still replace the subscription.
    frames = [({}, (4, 2, 4)), ({2: 1}, (4,)), ({0: 9}, (4,)), ({1: 10}, ()),
              ({}, (1,)), ({}, (4,)), ({2: 0, 0: 11, 1: 12}, (2, 4, 0, 4))]
    out, counts = exercise((7, 7, 0), 5, branch, frames)
    assert out == [(21, 7, 21), (21,), (21,), (), (10,), (30,), (11, 33, 11, 33)]
    assert counts == (16, 21)

    def chain(q, read, ask):
        return ask(q - 1) if q else read(0)

    vals = (None, 0, b"", "", "label", b"label", 10**18, -(10**18), None)
    exercise((1,), 24, chain, [({0: v}, (23, 0, 23)) for v in vals])
    label = "unchanged" * 64
    rebuilt = label.encode("ascii").decode("ascii")
    frames = [({}, (23,)), ({0: rebuilt}, (23, 0))]
    _, counts = exercise((label,), 24, chain, frames)
    assert counts == (24, 48)

    def direct(q, read, ask):
        return read(1 + read(0))

    frames = [({}, (0,)), ({0: 1}, (0,)), ({2: 9}, ()), ({}, (0,))]
    out, _ = exercise((0, 7, 7), 1, direct, frames)
    assert out == [(7,), (7,), (), (9,)]


def fanout():
    # Private edits move a subscriber into a hole. Later edits remove the
    # moved subscriber. A global edit reaches all branches by multiple routes.
    size = 96

    def compute(q, read, ask):
        if q == 0:
            return read(0)
        if q <= size:
            return ask(0) + read(0) + read(q) + read(q)
        return sum(ask(i) for i in range(1, size + 1))

    top = size + 1
    frames = [({}, (top, size, 1)), ({1: 0, 9: 0}, ()), ({size: 2}, (size, top)),
              ({2: 3, 5: 1, 10: 7}, (top, 2)), ({0: 99}, ()), ({0: 100}, (top,))]
    _, counts = exercise(tuple(range(size + 1)), size + 2, compute, frames)
    assert counts == (204, 392)


def removals():
    # Every initial ordering and deletion subset of five subscribers. Both
    # the shared child and the shared input need their reverse lists repaired.
    def compute(q, read, ask):
        return ask(0) + read(q) + read(6) if q else read(0)

    for order in permutations(range(1, 6)):
        for mask in range(32):
            changes = {p: -p for p in order if mask & (1 << (p - 1))}
            frames = [({}, order), (changes, ()), ({}, order[::-1]), ({0: 1, 6: 9}, order)]
            exercise(tuple(range(7)), 6, compute, frames)


def switches():
    states = list(product((None, "x", b"x"), (None, "x", b"x"), (0, 1)))
    frames = []
    for left in states:
        for right in states:
            frames.extend([(dict(enumerate(left)), (2, 0, 1, 2)),
                           (dict(enumerate(right)), ()), ({}, (2, 2))])
    exercise((0, 0, 0), 3, branch, frames)
    return len(states) ** 2


def random_checks(seed):
    rng = Random(seed)
    pool = (None, 0, -1, 5, "", b"", "text", b"text", "\ud800")

    def compute(q, read, ask):
        if q < 3:
            return read(q)
        gate = ask(q // 2)
        if gate is None:
            return read((q + 1) % 6)
        if type(gate) is bytes:
            return ask(q - 2)
        return ask(q - 1) if read(q % 6) else ask(q // 2)

    frames = []
    for _ in range(200):
        edits = {i: rng.choice(pool) for i in rng.sample(range(6), rng.randrange(7))}
        requests = tuple(rng.randrange(22) for _ in range(rng.randrange(18)))
        frames.append((edits, requests))
    exercise(pool[:6], 22, compute, frames)


def lifetime():
    callback = Log(branch)
    left = make((2, 7, 0), 5, callback)
    right = make((3, 4, 1), 5, callback)
    assert left.apply({0: 9}, (4,)) == (27,)
    assert right.apply({}, (4,)) == (12,)
    assert left.apply({2: 1}, (4,)) == (21,)
    assert right.apply({}, (4,)) == (12,)
    refs = weakref.ref(left), weakref.ref(right), weakref.ref(callback)
    del left, right, callback
    # Check immediate release on ordinary reference-counted CPython.
    gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)
    if sys.implementation.name != "cpython" or not gil_enabled():
        gc.collect()
    assert all(ref() is None for ref in refs)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run check.py with assertions enabled")
    edges()
    fanout()
    removals()
    count = switches()
    random_checks(1)
    random_checks(2)
    lifetime()
    print(f"OK - edge cases, fan-out, 3840 removal cases, {count} transitions, "
          "400 random frames, lifetime")
