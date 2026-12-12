"""Differential and targeted checks for dynamic requests."""

import sys
import weakref
from random import Random

from candidate import make


class Fresh:
    """Independent evaluation with memoization only within each frame."""

    def __init__(self, initial, compute):
        self.inputs = list(initial)
        self.compute = compute

    def ask(self, q):
        if q not in self.memo:
            self.memo[q] = self.compute(q, self.inputs.__getitem__, self.ask)
        return self.memo[q]

    def apply(self, edits, requests):
        for i, value in edits.items():
            self.inputs[i] = value
        self.memo = {}
        return tuple(map(self.ask, requests))


def same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for x, y in zip(got, expected):
        assert type(x) is type(y) and x == y


def check_links(engine):
    """Check reverse edges and the clean-cache invariant independently."""
    assert engine._active is None
    state = engine._state
    if state is None:
        assert engine._users is engine._deps is engine._head is None
        return
    reverse = [set() for _ in engine._users]
    for q, trace in enumerate(engine._deps):
        if trace is None:
            assert state[q] == 2 and engine._head[q] == -1
            continue
        first = next(iter(trace), -1)
        assert engine._head[q] == (q if first < 0 else engine._head[first])
        for code in trace:
            assert code < q
            reverse[code].add(q)
            if state[q] == 0 and code >= 0:
                assert state[code] == 0
    assert all(expected == set(users) for expected, users in zip(reverse, engine._users))


def replay(initial, count, compute, frames):
    oracle = Fresh(initial, compute)
    called = set()

    def observed(q, read, ask):
        # Every computation must be live and should run at most once.
        assert q in oracle.memo and q not in called
        called.add(q)
        return compute(q, read, ask)

    engine = make(initial, count, observed)
    saved = []
    edits = {}
    for frame, requests in frames:
        edits.clear()
        edits.update(frame)
        expected = oracle.apply(frame, requests)
        called.clear()
        actual = engine.apply(edits, requests)
        same(actual, expected)
        check_links(engine)
        assert tuple(edits) == tuple(frame)
        same(tuple(edits.values()), tuple(frame.values()))
        saved.append((actual, expected))
    edits.clear()
    for actual, expected in saved:
        same(actual, expected)


def example(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return read(1) + 1
    return ask(read(2))


def corner_cases():
    replay((), 0, example, [({}, ()), ({}, ())])
    replay((), 2, lambda q, r, a: a(0) if q else None,
           [({}, ()), ({}, (1, 0, 1)), ({}, (0,))])
    replay((2, 7, 0), 3, example, [({}, (2,)), ({0: 6}, ()),
                                     ({2: 1}, (2, 0, 2)), ({2: 0}, (2,))])

    def overlap(q, read, ask):
        if q == 0:
            return read(1)
        return 10 * read(0) + ask(0)

    replay((2, 7), 2, overlap, [({1: 9, 0: 5}, (1, 0, 1)),
                                ({0: 1}, (1,)), ({1: 8}, (1,))])

    def typed(q, read, ask):
        return type(ask(0)).__name__ if q else read(0)

    frames = [({}, (1, 0))]
    for value in (b"", "", 0, None, "x", b"x", "\udfff", -10**18, 10**18):
        frames += [({0: value}, ()), ({}, (1, 0, 1)), ({0: value}, (0,))]
    replay((None,), 2, typed, frames)

    def dormant(q, read, ask):
        return ask(q - 1) + 1 if q and read(0) else 0

    # Only live paths have a depth bound. Never force a dormant deep chain.
    replay((0,), 1500, dormant,
           [({}, (1499,)), ({0: 1}, ()), ({}, (23,)), ({0: 0}, (1499,))])

    def guarded(q, read, ask):
        if q == 1501:
            return 12 if ask(1500) else ask(1499)
        if q == 1500:
            return read(0) % 2
        return ask(q - 1) + 1 if q and read(1) else 0

    # Numerically sorting old children would enter the wrong branch here.
    replay((0, 0), 1502, guarded,
           [({}, (1501,)), ({0: 2}, (1501,)),
            ({0: 1, 1: 1}, (1501, 1501)), ({}, (23,)),
            ({1: 0, 0: 0}, (1501, 1499))])


def rewiring():
    # Instrument deterministic callbacks to check where work stops.
    calls = []

    def routed(q, read, ask):
        calls.append(q)
        if q < 3:
            return read(q)
        if q == 3:
            return ask(1 + ask(0))
        return 10 * ask(3) + ask(3)

    machine = make((0, 7, 7), 5, routed)
    same(machine.apply({}, (4, 3, 4)), (77, 7, 77))
    calls.clear()
    same(machine.apply({0: 1}, (4,)), (77,))
    assert 3 in calls and 4 not in calls
    calls.clear()
    same(machine.apply({2: 9}, ()), ())
    assert not calls
    same(machine.apply({1: 5}, (4, 1, 3, 4)), (99, 5, 9, 99))
    same(machine.apply({0: 0}, (4,)), (55,))
    # Resolve a shared child in an earlier frame, then ask its old parent.
    same(machine.apply({1: 13}, (1,)), (13,))
    same(machine.apply({}, (4,)), (143,))

    def reordered(q, read, ask):
        calls.append(q)
        if q < 2:
            return read(q)
        if q == 2:
            a, b = (1, 0) if read(2) else (0, 1)
            return ask(b) if ask(a) else 0
        if q < 5:
            return ask(2) % (q - 1)
        return 10 * ask(3) + ask(4)

    machine = make((6, 6, 0), 6, reordered)
    same(machine.apply({}, (5,)), (0,))
    calls.clear()
    same(machine.apply({2: 1}, (5,)), (0,))
    assert calls == [2]
    calls.clear()
    same(machine.apply({0: 7, 1: 0}, (5,)), (0,))
    assert sorted(calls) == [1, 2, 3, 4]
    calls.clear()
    same(machine.apply({1: 1}, (5,)), (11,))
    assert calls.count(0) == 1


def equal_prefix():
    def branches(q, read, ask):
        if q < 2:
            return read(q) % 2
        if q < 4:
            return ask(q - 2) + 10
        if q == 4:
            return ask(2) * 2 + ask(3)
        return ask(2) + 100

    graph = make((0, 0), 6, branches)
    same(graph.apply({}, (4, 3, 5)), (30, 10, 110))
    same(graph.apply({0: 2, 1: 2}, (4, 3, 5)), (30, 10, 110))
    assert graph._prune
    # Both first reads are live. Equal answers prevent a dirty wave to 5.
    same(graph.apply({1: 4, 0: 4}, (4, 3)), (30, 10))
    assert graph._state[5] == 0
    # Stop the eager pass at its second reader, then at its first.
    same(graph.apply({1: 5, 0: 6}, (4, 3)), (31, 11))
    same(graph.apply({1: 7, 0: 7}, (4, 3)), (33, 11))
    same(graph.apply({}, (5,)), (111,))
    check_links(graph)


def mode_changes():
    def total(q, read, ask):
        if q == 0:
            return sum(read(i) for i in range(4))
        return ask(0) * 2

    graph = make((1, 2, 3, 4), 2, total)
    same(graph.apply({}, (1,)), (20,))
    same(graph.apply({0: 4, 1: 5, 2: 6, 3: 7}, (1, 0, 1)), (44, 22, 44))
    same(graph.apply({0: 5, 1: 6, 2: 7, 3: 8}, (0, 1)), (26, 52))
    assert graph._state is None
    same(graph.apply({}, (0, 1)), (26, 52))
    same(graph.apply({1: 1}, ()), ())
    same(graph.apply({1: 2}, ()), ())
    same(graph.apply({}, (1,)), (44,))
    assert graph._state is not None
    check_links(graph)

    # A sustained cascade pauses tracking. A new root extends that pause.
    graph = make((0, 0, 0, 0), 2, total)
    for n in range(27):
        same(graph.apply({0: n}, (0,)), (n,))
        assert (graph._state is None) == (n >= 3)
    same(graph.apply({0: 27}, ()), ())
    same(graph.apply({}, (1,)), (54,))
    assert graph._state is None
    same(graph.apply({0: 28}, ()), ())
    same(graph.apply({}, (1, 0, 1)), (56, 28, 56))
    assert graph._state is not None
    check_links(graph)

    def moving(q, read, ask):
        return read(0) + q

    stream = [({0: i}, (min(i, 3),)) for i in range(8)]
    replay((9,), 64, moving, stream)


def work_counts():
    # Eight independent six-question chains, with parity at the leaves.
    calls = []

    def chain(q, read, ask):
        calls.append(q)
        return read(q) % 2 if q < 8 else ask(q - 8) + 1

    initial = tuple(range(8))
    roots = tuple(range(40, 48))
    graph = make(initial, 48, chain)
    fresh = Fresh(initial, chain)
    for step in range(10):
        edits = {i: i + 2 * step for i in range(8)}
        calls.clear()
        expected = fresh.apply(edits, roots)
        assert len(calls) == 48
        calls.clear()
        same(graph.apply(edits, roots), expected)
        assert len(calls) == (8 if step else 48)


def lifetime():
    class Opaque:
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("callbacks need no comparison")

        def __call__(self, q, read, ask):
            return ask(q - 1) if q else read(0)

    fn = Opaque()
    ref = weakref.ref(fn)
    left = make((2,), 24, fn)
    left_ref = weakref.ref(left)
    right = make((7,), 24, Opaque())
    same(left.apply({}, (23,)), (2,))
    same(right.apply({0: 9}, (23,)), (9,))
    same(left.apply({0: 4}, (23,)), (4,))
    del fn, left
    if sys.implementation.name == "cpython":
        assert ref() is None and left_ref() is None
    same(right.apply({}, (23,)), (9,))


def number(x):
    if type(x) is int:
        return x
    if type(x) is str:
        return 7 + sum(map(ord, x))
    if type(x) is bytes:
        return 13 + sum(x)
    return 19


def mixed(q, read, ask):
    if q < 10:
        return read(q)
    base = (q // 10 - 1) * 10
    gate = number(read(q % 17))
    child = base + (gate + q) % 10
    value = number(ask(child))
    if value % 3 == 1:
        return ask(child)
    if value % 2:
        other = ask(base + (q + value) % 10)
    else:
        other = read((gate + value) % 17)
    k = (gate + 3 * value + number(other)) % 1009
    return (None, k, str(k), bytes([k % 256]))[k % 4]


def generated(seed):
    rng = Random(seed)
    pool = (None, 0, 1, 10**18, -10**18, "", b"", "x", b"x", "\udffe", b"\xff")
    initial = tuple(rng.choice(pool) for _ in range(17))
    frames = []
    for _ in range(160):
        keys = rng.sample(range(17), rng.choice((0, 1, 2, 5, 17)))
        edits = {i: rng.choice(pool) for i in keys}
        requests = tuple(rng.choices(range(120), k=rng.choice((0, 1, 10, 40))))
        frames.append((edits, requests))
    replay(initial, 120, mixed, frames)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    corner_cases()
    rewiring()
    equal_prefix()
    mode_changes()
    work_counts()
    lifetime()
    generated(1)
    generated(2)
    print("All dynamic request, cutoff, lifetime and replay checks passed.")
