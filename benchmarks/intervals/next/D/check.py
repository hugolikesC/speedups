"""Compare a trusted interval.py and the independent implementation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    """The callbacks have access to value. The evaluator sees an opaque object."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected or changed")

    __setattr__ = __repr__ = __bool__ = __eq__ = __lt__ = forbidden


def check_pair(a, b):
    assert type(a) is type(b) is tuple and len(a) == len(b) == 2
    assert type(a[0]) is type(b[0]) is int and a[0] == b[0]
    assert type(a[1]) is type(b[1])
    if type(a[1]) is Box:
        assert a[1].value == b[1].value
    else:
        assert a[1] == b[1]


def ordered(base, make, seed, states, width):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        record = []
        for i, token in enumerate(piece, offset):
            record.append((state, token.value, i))
            state = (state * state + i + token.value) % states
        return state, Box(tuple(record))

    def join(x, y):
        return Box(x.value + y.value)

    n = 47
    items = tuple(Box(pick(15)) for _ in range(n))
    identity = Box(())
    original = base(items, scan, join, identity, states=states, width=width)
    current = make(base, items, scan, join, identity, states=states, width=width)
    saved = []

    def query(lo, hi, state=0):
        left = original.query(lo, hi, state)
        right = current.query(lo, hi, state)
        check_pair(left, right)
        saved.append((left, right))

    # Cross both clipped and interior boundaries on all possible intervals.
    for lo in range(n + 1):
        for hi in range(lo, n + 1):
            query(lo, hi, pick(states))
    for i in range(100):
        s, pos = pick(states), pick(n)
        if i % 23 == 0:
            assert original.clear() is current.clear() is None
        if i % 4 == 0:
            edits = ((pos, Box(-2)), (pick(n), Box(i)), (pos, Box(1)))
            assert original.replace(edits) is current.replace(edits) is None
            query(0, n, s)
            query(0, min(n, width), s)
            start = (width - 1) % n
            query(start, min(n, start + width), s)
        edits = ()
        assert original.replace(edits) is current.replace(edits) is None
        times = pick(100)
        a, b = original.repeat(pos, times, s), current.repeat(pos, times, s)
        check_pair(a, b)
        saved.append((a, b))
        query(pos, pos + pick(n + 1 - pos), s)
    for a, b in saved:
        check_pair(a, b)


def edge_cases(base, make):
    def first(part, lo, state):
        return state, next((x for x in part if x is not None), None)

    def either(left, right):
        return right if left is None else left

    empty = make(base, (), first, either, None)
    check_pair(empty.query(0, 0), (0, None))
    data = (None,) * 35
    v = make(base, data, first, either, None, width=3)
    u = base(data, first, either, None, width=3)
    for edits in ((), ((30, b""),), ((31, b"z"),), ((0, False),),
                  ((0, 0),), ((0, None), (30, None)), ((31, None),)):
        assert v.replace(edits) is u.replace(edits) is None
        check_pair(v.query(0, 35), u.query(0, 35))
        check_pair(v.repeat(30, (1 << 63) - 1), u.repeat(30, (1 << 63) - 1))
        for lo in range(22):
            check_pair(v.query(lo, lo + 14), u.query(lo, lo + 14))


def paths(base, make):
    # A tail entering a cycle at a different position for each item.
    # The output acts on a three-element set. Composition is noncommutative.
    def scan(piece, offset, state):
        actions = ((1, 2, 0), (2, 1, 0), (0, 2, 1))
        result = (0, 1, 2)
        for i, item in enumerate(piece, offset):
            mapping = actions[(item + state + i) % 3]
            state = state + 1 if state < 8 else item % 5
            result = tuple(mapping[k] for k in result)
        return state, Box(result)

    def compose(x, y):
        return Box(tuple(y.value[i] for i in x.value))

    args = (tuple(range(80)), scan, compose, Box((0, 1, 2)))
    u, v = base(*args, states=9), make(base, *args, states=9)
    saved = []
    for i in range(80):
        for count in (1, 2, 8, 11, 13, 0):
            check_pair(v.repeat(i, count, 0), u.repeat(i, count, 0))
    for edits in ((), ((1, 17), (1, 9)), ((0, 3), (1, 2), (2, 1))):
        v.replace(edits)
        u.replace(edits)
        for i in (0, 1, 2):
            for s in (5, 2, 7, 0, 8, 1, 3, 6, 4):
                for k in (0, 1, (1 << 63) - 1, 2, 3, 4, 8, 12, 31, 10**12 + s):
                    a, b = u.repeat(i, k, s), v.repeat(i, k, s)
                    check_pair(a, b)
                    saved.append((a, b))
    for a, b in saved:
        check_pair(a, b)


def audit(base, make):
    def run(factory, mode):
        visits = calls = joins = 0
        states = 97 if mode == "laps" else 1

        def scan(piece, offset, state):
            nonlocal visits, calls
            calls += 1
            visits += len(piece)
            total = 0
            for i, x in enumerate(piece, offset):
                total += state + i + x
                state = (state + 1) % states
            return state, total

        def add(a, b):
            nonlocal joins
            joins += 1
            return a + b

        obj = factory(tuple(range(1024)), scan, add, 0, width=64, states=states)
        if mode == "short":
            answers = [obj.query(i, i + 17) for _ in range(5) for i in range(12)]
        elif mode == "distant edits":
            answers = []
            for j in range(5):
                obj.replace(((900, -j),))
                answers.extend(obj.query(i, i + 17) for i in range(12))
        elif mode in ("overlap", "unaligned"):
            a, b = (0, 0) if mode == "overlap" else (3, 7)
            answers = [obj.query(i * 16 + a, 768 + j * 16 + b)
                       for i in range(12) for j in range(12)]
        elif mode == "laps":
            length = (1 << 45) - 3
            answers = [obj.repeat(7, length)]
            laps, rest = divmod(length, 97)
            assert answers == [(rest, length * 14 + laps * sum(range(97)) + sum(range(rest)))]
        else:
            obj.replace(((100, -1),))
            answers = [obj.query(0, 1024)]
        return answers, (visits, calls, joins)

    print("mode | original (visits, scans, joins) | candidate")
    for mode in ("short", "distant edits", "overlap", "unaligned", "laps", "one edit then stop"):
        a, before = run(base, mode)
        b, after = run(lambda *args, **kw: make(base, *args, **kw), mode)
        for x, y in zip(a, b, strict=True):
            check_pair(x, y)
        print(mode, before, after, sep=" | ")


def main(path):
    base = load("original", path).Interval
    make = load("candidate", Path(__file__).with_name("candidate.py")).make
    for seed in (1, 2):
        for states, width in ((1, 1), (1, 7), (1, 13), (1, 20), (7, 3), (9, 64)):
            ordered(base, make, seed, states, width)
    edge_cases(base, make)
    paths(base, make)
    audit(base, make)
    print("Checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run python3 -B check.py path/to/interval.py with assertions enabled")
    main(sys.argv[1])
