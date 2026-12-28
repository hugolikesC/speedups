"""Differential validation with opaque data and deterministic work counts."""

import importlib.util
import sys
from random import Random

from candidate import make


class Box:
    __slots__ = ("value",)

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def _blocked(self, *args):
        raise AssertionError("unexpected access to an opaque object")

    __hash__ = __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = __setattr__ = _blocked


def unpack(reply):
    assert type(reply) is tuple and len(reply) == 2
    s, value = reply
    assert type(s) is int and type(value) is Box and type(value.value) is tuple
    assert all(type(x) is tuple and all(type(i) is int for i in x) for x in value.value)
    return s, value.value


def differential(base, seed, n, width, states):
    rng = Random(seed)
    items = tuple(Box(rng.randrange(9)) for _ in range(n))
    zero = Box(())

    def scan(piece, pos, s):
        assert type(piece) is tuple and piece
        result = []
        for i, item in enumerate(piece, pos):
            result.append((i, s, item.value))
            s = (3 * s + item.value + i) % states
        return s, Box(tuple(result))

    def join(a, b):
        return Box(a.value + b.value)

    reference = base(items, scan, join, zero, width=width, states=states)
    tested = make(base, items, scan, join, zero, width=width, states=states)
    separate = make(base, items, scan, join, zero, width=width, states=states)
    pristine = unpack(reference.query(0, n))
    current, saved = list(items), []

    def compare(method, *args):
        wanted = getattr(reference, method)(*args)
        got = getattr(tested, method)(*args)
        if method in ("clear", "replace"):
            assert wanted is got is None
        else:
            assert unpack(got) == unpack(wanted)
            saved.append((got, unpack(wanted)))

    compare("replace", ())
    for _ in range(260):
        s = rng.randrange(states)
        action = rng.randrange(16)
        if not n or action < 8:
            lo = rng.randrange(n + 1)
            hi = rng.randrange(lo, n + 1)
            compare("query", lo, hi, s)
        elif action < 11:
            compare("repeat", rng.randrange(n), rng.randrange(95), s)
        elif action < 15:
            i = rng.randrange(n)
            edits = [(i, current[i]), (i, Box(101)), (i, Box(-7))]
            if action == 14:
                edits.extend((rng.randrange(n), Box(j)) for j in range(n))
            compare("replace", tuple(edits))
            for i, item in edits:
                current[i] = item
            compare("query", 0, n, s)
        else:
            compare("clear")
    assert unpack(separate.query(0, n)) == pristine
    del tested, separate, reference
    assert all(unpack(got) == value for got, value in saved)


class Meter:
    def __init__(self):
        self.visits = self.joins = 0

    def scan(self, piece, offset, state):
        self.visits += len(piece)
        return state, sum(piece)

    def join(self, a, b):
        self.joins += 1
        return a + b


def trace(engine, scenario):
    rng = Random(1)
    if scenario == "boundaries":
        for k in range(40):
            for mid in (512, 1536):
                yield engine.query(mid - 250 - k, mid + 250 + k)
    elif scenario == "edits":
        for k in range(32):
            i = (300 if k < 16 else 1500) + k % 5
            engine.replace(((i, -k - 10),))
            yield engine.query(0, 2048)
    elif scenario == "scattered":
        for _ in range(80):
            yield engine.query(rng.randrange(900), 1100 + rng.randrange(900))
    else:
        # Switch between scales and centers. Many long spans overlap
        # without sharing an endpoint or even the same pivot.
        for _ in range(80):
            lo = rng.randrange(1450)
            yield engine.query(lo, lo + rng.randrange(64, 598))


def counts(base):
    for name in ("boundaries", "edits", "scattered", "moving"):
        items = tuple(range(2048))
        a, b = Meter(), Meter()
        ref = base(items, a.scan, a.join, 0, width=32)
        test = make(base, items, b.scan, b.join, 0, width=32)
        expected = tuple(trace(ref, name))
        assert tuple(trace(test, name)) == expected
        print(name, len(expected), "queries, items and joins",
              (a.visits, a.joins), (b.visits, b.joins))
    def cycle(meter):
        def step(piece, pos, state):
            meter.visits += 1
            return (state + 1) % 31, state - 8
        return step

    a, b = Meter(), Meter()
    ref = base((0,), cycle(a), a.join, 0, states=31)
    test = make(base, (0,), cycle(b), b.join, 0, states=31)
    for s in range(31):
        count = (1 << 60) + 17 * s
        assert ref.repeat(0, count, s) == test.repeat(0, count, s)
    print("cycle 31 requests, items and joins", (a.visits, a.joins), (b.visits, b.joins))


def boundaries(base):
    values = list(range(133))
    test = make(base, tuple(values), lambda p, i, s: (s, p), lambda a, b: a + b, (),
                width=7)
    for round_no in range(5):
        for i in range(1, 65):
            for lo, hi in ((64 - i, 65 + i), (i // 2, 132 - i)):
                assert test.query(lo, hi) == (0, tuple(values[lo:hi]))
        for i in (0, 63, 64, 131, 132, 2, 7):
            values[i] = -round_no - i
            test.replace(((i, values[i]),))
            assert test.query(1, 132) == (0, tuple(values[1:132]))
            assert test.query(0, 133) == (0, tuple(values))
    # None is a valid contribution, even inside a cached repeated orbit.
    empty = make(base, (None,) * 19, lambda p, i, s: (s, None),
                 lambda a, b: None, None, width=1)
    assert empty.query(2, 17) == empty.repeat(0, 2**63 - 1) == (0, None)


def huge(base):
    # A short transient followed by a cycle of noncommuting substitutions.
    transitions = (1, 2, 3, 4, 5, 6, 7, 3)
    unit = (0, (0, 1, 2))

    def join(a, b):
        return a[0] + b[0], tuple(b[1][i] for i in a[1])

    def scan(piece, offset, state):
        acc = unit
        for i, item in enumerate(piece, offset):
            rule = (1, 2, 0) if (state + item + i) % 3 else (1, 0, 2)
            acc = join(acc, (1, rule))
            state = transitions[state]
        return state, acc

    args = ((1, 2), scan, join, unit)
    ref = base(*args, states=8)
    test = make(base, *args, states=8)
    for edit in ((), ((1, 8), (1, 6))):
        ref.replace(edit)
        test.replace(edit)
        for n in (2**63 - 1, 0, 1, 2, 3, 4, 7, 13, 10**12):
            for s in range(8):
                got = test.repeat(1, n, s)
                assert got == ref.repeat(1, n, s) and got[1][0] == n


def main(path):
    spec = importlib.util.spec_from_file_location("trusted_interval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states in (1, 7):
            for n, width in ((0, 1), (1, 5), (13, 1), (51, 5), (107, 8)):
                differential(base, seed, n, width, states)
    huge(base)
    boundaries(base)
    counts(base)
    print("All interval checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
