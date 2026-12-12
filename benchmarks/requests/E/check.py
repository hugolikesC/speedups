"""Differential checks for nested queries. Run with python3 -B -bb check.py."""

import gc
import sys
from random import Random
from weakref import ref

from candidate import make


class Questions:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("opaque callback compared")

    def __call__(self, q, read, ask):
        if q < 2:
            return read(q)
        if q == 2:
            return ask(read(2))
        if q == 3:
            return read(3) if ask(2) is None else ask(2)
        if q == 4:
            return read(4) if ask(2) is None else ask(1 - read(2))
        if q == 5:
            return ask(3) if ask(2) is not None else ask(4)
        if q == 6:
            return repr((ask(5), ask(3), ask(4), ask(5)))
        return read(3 + read(2))


def _verify(actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError("wrong result type or length")
    for i, (got, want) in enumerate(zip(actual, expected)):
        if type(got) is not type(want) or got != want:
            raise AssertionError(f"request {i} returned {got!r}, expected {want!r}")


class Trial:
    def __init__(self, initial, count, compute):
        self.engine = make(initial, count, compute)
        self.inputs = list(initial)
        self.compute = compute
        self.edits = {}
        self.history = []

    def answer(self, q):
        # Recompute every occurrence from the current inputs, without a cache.
        return self.compute(q, self.inputs.__getitem__, self.answer)

    def frame(self, updates, requests):
        for i, value in updates.items():
            self.inputs[i] = value
        expected = tuple(self.answer(q) for q in requests)
        self.edits.update(updates)
        actual = self.engine.apply(self.edits, requests)
        _verify(actual, expected)
        if repr(self.edits) != repr(updates):
            raise AssertionError("edits were modified")
        self.edits.clear()
        self.history.append((actual, expected))

    def finish(self):
        for actual, expected in self.history:
            _verify(actual, expected)
        return len(self.history)


def _streams():
    compute = Questions()
    a = Trial((b"x", b"x", 0, None, "", 0), 8, compute)
    b = Trial((None, "x", 1, 0, b"", 1), 8, compute)
    all_ids = (6, 2, 5, 4, 3, 7, 0, 1, 6)
    a.frame({}, ())
    b.frame({2: 0}, all_ids)
    a.frame({}, all_ids)
    a.frame({2: 1}, (5, 5))  # Equal answer, different dependency.
    a.frame({1: "x"}, (5, 2, 5))
    for i in range(12):
        a.frame({0: i, 3: -i}, () if i % 2 else (1,))
    a.frame({2: 0, 0: None, 4: b"X"}, ())
    b.frame({1: b"x", 4: 10**18}, (5, 6, 7))
    a.frame({}, all_ids[::-1])
    a.frame({2: 1, 1: None}, (6,))
    a.frame({1: 0}, (6, 5, 2, 2))
    b.frame({}, all_ids)
    values = (None, b"", "", b"x", "x", "\ud800", 0, -1, 10**18, -(10**18))
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(48):
            edits = {i: rng.randrange(2) if i == 2 else rng.choice(values)
                     for i in rng.sample(range(6), rng.randrange(7))}
            requests = tuple(rng.randrange(8) for _ in range(rng.randrange(10)))
            rng.choice((a, b)).frame(edits, requests)
    return a.finish() + b.finish()


def _chain(q, read, ask):
    return ask(q - 1) if q else read(0)


def _dormant_and_colliding():
    def links(q, read, ask):
        return read(q) if q < 32 else ask(q - 32)

    live = tuple(range(32, 63))
    t = Trial(tuple(range(32)), 64, links)
    t.frame({}, live + (63,))
    # Leave question 63 alone for more than one full rotation of dirty
    # cells. Only then change its input, on a frame with no requests.
    for step in range(22):
        t.frame({step: 500 + step}, live)
    t.frame({31: None}, ())
    t.frame({}, (63, 31, 63))

    def aliases(q, read, ask):
        if q < 2048:
            return read(q % 1024)
        if q == 2048:
            return read(1024)
        if q == 2049:
            return ask(0) if read(1) else ask(2048)
        return repr((ask(2049), ask(0), ask(2048)))

    # These questions and inputs deliberately collide in the bounded masks.
    u = Trial(tuple(range(1025)), 4097, aliases)
    ids = (4096, 2049, 2048, 0, 1, 2, 3, 4, 5, 6, 7)
    for edits in ({}, {1024: b"same"}, {0: "same"}, {1: 0}, {1024: None},
                  {0: None}, {1: 1}, {0: 5, 1024: "changed"}):
        u.frame(edits, ids)
    return t.finish() + u.finish()


def _switches():
    def shared(q, read, ask):
        if q < 16:
            return read(0) if read(24) else read(q)
        return ask(q - 16)

    roots = tuple(range(16, 32)) + (16, 25)
    a = Trial(tuple(range(24)) + (0,), 32, shared)
    a.frame({}, roots)
    a.frame({24: 1}, roots)
    a.frame({24: 0, 0: b"change"}, roots)
    a.frame({5: None}, roots)
    a.frame({i: 1000 + i for i in range(25)}, roots)
    a.frame({24: 0}, ())
    a.frame({1: "new"}, roots[::-1])
    a.frame({5: b""}, roots)

    def skew(q, read, ask):
        return read(q % 3) if q < 16 else ask(q - 16)

    # Most answers fail validation several times, then demand returns
    # after a direct interval. No stale direct result may enter a trace.
    b = Trial(tuple(range(32)), 32, skew)
    b.frame({}, roots)
    for i in range(1, 34):
        b.frame({0: i, 1: -i}, roots)
    b.frame({2: None}, ())
    b.frame({}, roots)
    return a.finish() + b.finish()


def _work(dense):
    # Compare against a closed form, with one counter per query. Each
    # parent asks its child twice, and some roots appear twice as well.
    counts = [0] * 128

    def observed(q, read, ask):
        counts[q] += 1
        if q < 32:
            return read(q)
        return ask(q - 32) + ask(q - 32)

    data = list(range(32))
    engine = make(tuple(data), 128, observed)
    requests = tuple(range(96, 128)) + (127, 96)
    total = 0
    for step in range(32):
        counts[:] = [0] * 128
        keys = range(32) if dense else (step,)
        edits = {k: 100 * step + k for k in keys} if step else {}
        for k, value in edits.items():
            data[k] = value
        expected = tuple(data[q - 96] * 8 for q in requests)
        _verify(engine.apply(edits, requests), expected)
        if max(counts) > 1:
            raise AssertionError("duplicate computation in one frame")
        total += sum(counts)
    expected_calls = 4096 if dense else 252
    if total != expected_calls:
        raise AssertionError(f"got {total} calls, expected {expected_calls}")
    return 32


def _release():
    # Immediate reference-count reclamation is specific to CPython.
    if sys.implementation.name != "cpython":
        return
    enabled = gc.isenabled()
    gc.disable()
    try:
        compute = Questions()
        engine = make((None, 1, 0, b"x", "", 0), 8, compute)
        witnesses = [ref(compute)]  # Works for engines without __weakref__.
        try:
            witnesses.append(ref(engine))
        except TypeError:
            pass
        engine.apply({}, (6, 4))
        engine.apply({2: 1}, (5, 6))
        del engine, compute
        if any(witness() is not None for witness in witnesses):
            raise AssertionError("engine or compute retained after release")
    finally:
        if enabled:
            gc.enable()


def check():
    empty = Trial((), 0, _chain)
    empty.frame({}, ())
    constants = Trial((), 3, lambda q, read, ask: ask(q - 1) if q else None)
    constants.frame({}, (2, 0, 1, 2, 1, 2, 0, 0))
    constants.frame({}, (1,))
    chain = Trial((None,), 24, _chain)
    chain.frame({0: b"x"}, (23, 0, 23))
    chain.frame({0: "x"}, ())
    chain.frame({}, (23, 22, 1))
    chain.frame({0: None}, (23,))
    deep = Trial((2, 3), 24, _chain)
    deep.frame({}, (23,) * 8)
    deep.frame({1: None}, (22, 23))
    deep.frame({0: b"x"}, (23, 22, 0))
    _release()
    return (empty.finish() + constants.finish() + chain.finish() + deep.finish()
            + _streams() + _dormant_and_colliding() + _switches() + _work(False) + _work(True))


if __name__ == "__main__":
    print(f"OK, {check()} differential frames and lifetime check")
