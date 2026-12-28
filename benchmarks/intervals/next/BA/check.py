"""Usage: python3 -B check.py PATH_TO_INTERVAL_PY"""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used as a control signal")

    __eq__ = __lt__ = __bool__ = __len__ = __iter__ = __setattr__ = forbidden


def ordered(base, states, width, seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        steps = []
        for i, item in enumerate(piece, offset):
            steps.append((i, state, item.value))
            state = (state * 2 + item.value + i) % states
        return state, Opaque(tuple(steps))

    def join(left, right):
        return Opaque(left.value + right.value)

    n = 71
    data = [Opaque(pick(21)) for _ in range(n)]
    empty = Opaque(())
    engine = make(base, tuple(data), scan, join, empty, width=width, states=states)
    other = make(base, tuple(data), scan, join, empty, width=width, states=states)
    saved = []

    def expect(result, state, positions):
        steps = []
        for p in positions:
            value = data[p].value
            steps.append((p, state, value))
            state = (2 * state + value + p) % states
        assert type(result) is tuple and len(result) == 2 and type(result[0]) is int
        assert type(result[1]) is Opaque
        assert result[0] == state and result[1].value == tuple(steps)
        if not steps:
            assert result[1] is empty
        saved.append((result, state, tuple(steps)))

    def ask(lo, hi, s=0):
        expect(engine.query(lo, hi, s), s, range(lo, hi))

    def replace(edits):
        assert engine.replace(edits) is None
        for p, v in edits:
            data[p] = v

    original = other.query(0, n)[1].value
    ask(0, 0)
    ask(n, n, states - 1)
    for i in range(12):
        ask(21 - i, 46 + i)
    for lo in (0, 2, 5, 14, 15):
        for hi in (n, n - 1, 59, 55, 54):
            ask(lo, hi)
    ask(2, 69)
    for p in (20, 20, 20, 1, 60, 4, 17, 68, 69, 70):
        replace(((p, Opaque(11)), (p, Opaque(pick(13)))))
        ask(0, 0)
        ask(2, 69)
    for i in range(4):
        replace(((24, Opaque(i)),))
        replace(((25, Opaque(i * 2)),))
        ask(3, 68, states - 1)
    replace(tuple((i, Opaque(i)) for i in reversed(range(n))))
    ask(2, 69)
    for i in range(140):
        mode = pick(10)
        if mode < 4:
            lo = pick(n + 1)
            ask(lo, lo + pick(n - lo + 1), pick(states))
        elif mode < 7:
            p, length, s = pick(n), pick(32), pick(states)
            expect(engine.repeat(p, length, s), s, [p] * length)
        elif mode < 9:
            replace(tuple((pick(n), Opaque(pick(40))) for _ in range(pick(10))))
        else:
            assert engine.clear() is None
            ask(0, n)
    assert original == other.query(0, n)[1].value
    assert engine.clear() is None
    del engine, other
    assert all(ans[0] == s and ans[1].value == seq for ans, s, seq in saved)


def neutral(base):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        return state, None

    def join(a, b):
        assert a is b is None
        return None

    empty = make(base, (), scan, join, None)
    assert empty.query(0, 0) == (0, None)
    e = make(base, (None,) * 32, scan, join, None, width=1)
    for lo in range(16):
        for hi in range(16, 33):
            assert e.query(lo, hi) == (0, None)
    assert e.repeat(3, (1 << 63) - 1) == (0, None)
    e.replace(((3, None),))
    e.clear()
    assert e.repeat(3, 7) == (0, None)


# Composition of permutations preserves order with a constant-size result.
_UNIT = (0, 1, 2)
_MOVES = ((1, 0, 2), (0, 2, 1), (2, 0, 1))


def compose(left, right):
    return right[left[0]], right[left[1]], right[left[2]]


def orbits(base):
    # Tail into a three-cycle, a second cycle, and a self-loop.
    first = (1, 2, 3, 4, 5, 3, 7, 6, 8)
    second = (8, 2, 4, 3, 6, 5, 7, 8, 1)

    def scan(piece, offset, state):
        assert len(piece) == 1
        return piece[0][state], _MOVES[(state + offset) % 3]

    items = first, second
    a = base(items, scan, compose, _UNIT, states=9)
    b = make(base, items, scan, compose, _UNIT, states=9)
    saved = []
    for edits in ((), ((0, second), (1, first)), ((1, first), (1, second))):
        a.replace(edits)
        b.replace(edits)
        for i in (0, 1):
            for s in (8, 1, 3, 0, 7, 6, 2, 4, 5):
                for count in (0, 1, 2, 7, 12, 5, 6, 29, 1 << 42, (1 << 63) - 1):
                    wanted = a.repeat(i, count, s)
                    got = b.repeat(i, count, s)
                    assert got == wanted
                    saved.append((got, wanted))
    b.clear()
    del a, b
    assert all(actual == expected for actual, expected in saved)


def measure(base, candidate, name):
    scans = visits = joins = 0
    states = 17 if name in ("rotations", "changing states") else 1

    def scan(piece, offset, state):
        nonlocal scans, visits
        scans += 1
        visits += len(piece)
        result = _UNIT
        for i, v in enumerate(piece, offset):
            result = compose(result, _MOVES[(v + state + i) % 3])
            state = (state + v + 1) % states
        return state, result

    def join(a, b):
        nonlocal joins
        joins += 1
        return compose(a, b)

    data = tuple(i % 9 for i in range(1024))
    if candidate:
        e = make(base, data, scan, join, _UNIT, width=16, states=states)
    else:
        e = base(data, scan, join, _UNIT, width=16, states=states)
    out = []
    if name == "crossings":
        for i in range(8):
            for j in range(8):
                out.append(e.query(3 + 11 * i, 1021 - 13 * j))
    elif name == "growth":
        for i in range(48):
            out.append(e.query(430 - i, 580 + i))
    elif name in ("local edits", "fixed edits"):
        for i in range(32):
            p = 484 + i % 8 if name == "local edits" else 484
            e.replace(((p, 20 + i),))
            out.append(e.query(1, 1023))
    elif name == "disjoint":
        for i in range(8):
            out.append(e.query(128 * i + 1, 128 * i + 114))
    elif name == "rotations":
        for i in range(34):
            out.append(e.repeat(0, (1 << 40) + i, i % states))
    else:
        for i in range(48):
            out.append(e.query(2 + i, 917 + i % 9, i % states))
    return out, (scans, visits, joins)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    neutral(base)
    orbits(base)
    for seed in (1, 2):
        for width in (1, 5, 12, 64):
            for states in (1, 7):
                ordered(base, states, width, seed)
    print("case / answers / original and candidate (scans, positions, joins)")
    for name in ("crossings", "growth", "local edits", "fixed edits", "rotations",
                 "changing states", "disjoint"):
        expected, work = measure(base, False, name)
        actual, other = measure(base, True, name)
        assert actual == expected
        print(name, len(actual), work, other)
    print("Checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
