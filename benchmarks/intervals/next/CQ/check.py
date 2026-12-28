"""Pass a reviewed interval.py path as the first argument."""

import importlib.util
import sys
from random import Random

from candidate import make


class Opaque:
    """Only the test callbacks and comparison oracle may read the payload."""

    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def _reject(self, *args):
        raise AssertionError("illegal opaque operation")

    __eq__ = __lt__ = __bool__ = __repr__ = __setattr__ = _reject


def compare(base, seed, n, width, states):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    # Each token captures the absolute offset, input state and item.
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        tokens = []
        for i, x in enumerate(piece, offset):
            tokens.append((i, state, x.payload))
            state = (2 * state + x.payload + i) % states
        return state, Opaque(tuple(tokens))

    def join(a, b):
        return Opaque(a.payload + b.payload)

    def read(reply):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is int and type(reply[1]) is Opaque
        return reply[0], reply[1].payload

    initial = tuple(Opaque(pick(23)) for _ in range(n))
    data = list(initial)
    zero = Opaque(())
    ref = base(initial, scan, join, zero, width=width, states=states)
    engine = make(base, initial, scan, join, zero, width=width, states=states)
    keep = []

    def verify(method, a, b, s):
        reply = getattr(engine, method)(a, b, s)
        other = getattr(ref, method)(a, b, s)
        indices = range(a, b) if method == "query" else (a,) * b
        trace = []
        for i in indices:
            value = data[i].payload
            trace.append((i, s, value))
            s = (value + i + s + s) % states
        expected = (s, tuple(trace))
        assert read(reply) == read(other) == expected
        if len(keep) < 20:
            keep.append((reply, expected))

    def replace(batch):
        assert engine.replace(batch) is None and ref.replace(batch) is None
        for i, x in batch:
            data[i] = x

    def clear():
        assert engine.clear() is None and ref.clear() is None

    verify("query", 0, n, 0)
    replace(())
    if n:
        for s in range(states):
            for k in (0, 1, 3, 8, 9, states + 1, 47, 111, 9):
                verify("repeat", n - 1, k, s)
        replace(((n - 1, Opaque(42)), (n - 1, Opaque(19))))
        verify("repeat", n - 1, 111, 0)
    if n < 24:
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                verify("query", lo, hi, pick(states))
    for step in range(230):
        if step in (57, 151):
            clear()
        if n and step in (36, 75, 107, 166, 199):
            count = n if step == 107 else 3
            batch = tuple((pick(n), Opaque(pick(50))) for _ in range(count))
            replace(batch + ((0, data[0]),))
        if n and step % 6 == 0:
            verify("repeat", pick(n), pick(72), pick(states))
        elif step % 5 == 0:
            verify("query", 0, n, pick(states))
        else:
            a, b = sorted((pick(n + 1), pick(n + 1)))
            verify("query", a, b, pick(states))
    del engine
    assert all(read(value) == expected for value, expected in keep)


def counts(base, states, starts, lengths):
    # The ordered contribution is length, sum, first moment (zero-based).
    # Shift the right contribution's origin by the left contribution's length.
    def run(factory):
        costs = [0, 0]

        def scan(piece, offset, state):
            assert piece == (1,) and offset == 1
            costs[0] += 1
            return (state + 1) % states, (1, state, 0)

        def join(a, b):
            costs[1] += 1
            return a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[0] * b[1]

        engine = factory((0, 1), scan, join, (0, 0, 0), states=states)
        for start in starts:
            lap = [(start + i) % states for i in range(states)]
            mass = sum(lap)
            moment = sum(i * x for i, x in enumerate(lap))
            for n in lengths:
                rounds, end = divmod(n, states)
                rest = lap[:end]
                total = rounds * mass + sum(rest)
                weighted = (rounds * moment + states * mass * rounds * (rounds - 1) // 2
                            + sum((rounds * states + i) * x for i, x in enumerate(rest)))
                answer = engine.repeat(1, n, start)
                assert answer == ((start + n) % states, (n, total, weighted))
        return tuple(costs)

    original = run(base)
    proposed = run(lambda *a, **kw: make(base, *a, **kw))
    print(states, len(starts) * len(lengths), "base", original, "candidate", proposed)


def extra(base):
    def scan(piece, offset, state):
        # A tail with a shared, nontrivial cycle.
        return (state + 1 if state < 28 else 24), None

    factory = lambda: make(base, (Opaque(0),), scan, lambda a, b: None, None, states=29)
    left, right = factory(), factory()
    for start in (12, 9, 0, 11, 25, 26, 28, 1):
        for count in (0, 10, 19, 20, 29, 77, 2**63 - 1):
            raw = start + count
            end = raw if raw < 24 else 24 + (raw - 24) % 5
            for obj in (left, right):
                assert obj.repeat(0, count, start) == (end, None)
        right.clear()


def main(path):
    spec = importlib.util.spec_from_file_location("checked_interval", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        for n, width, states in ((0, 1, 3), (1, 5, 1), (19, 3, 5), (21, 1, 1),
                                 (17, 4, 24),
                                 (281, 17, 13), (415, 6, 1), (737, 128, 1)):
            compare(base, seed, n, width, states)
    extra(base)
    print("states requests and (singleton scans, joins)")
    counts(base, 127, (0,), (1 << 45,))
    counts(base, 31, range(31), (2**63 - 1, 2**43, 33, 3))
    counts(base, 127, (0,), range(32, 64))
    counts(base, 127, range(32), (32,))
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
