"""Pass the reviewed interval.py path as the first argument."""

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
        raise AssertionError("opaque object used as a key, inspected or changed")

    __bool__ = __eq__ = __lt__ = __repr__ = __len__ = __getitem__ = __setattr__ = forbidden


def callbacks(states):
    # Compose affine maps over a small residue ring in traversal order.
    def join(left, right):
        a, b = left.value
        c, d = right.value
        return Opaque((a * c % 1009, (b * c + d) % 1009))

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        a, b = 1, 0
        for i, obj in enumerate(piece, offset):
            x = obj.value
            c = (i + q + x) % 7 + 1
            a, b = a * c % 1009, (b * c + x - i + q) % 1009
            q = (q * (x % 3) + i + x) % states
        return q, Opaque((a, b))

    return scan, join, Opaque((1, 0))


def reference_repeat(data, ops, states, i, count, q):
    scan, join, value = ops
    # Exponentiate the entire transition map, independent of orbit discovery.
    steps = [scan((data[i],), i, s) for s in range(states)]
    while count:
        if count & 1:
            q, add = steps[q]
            value = join(value, add)
        count >>= 1
        if count:
            steps = [(steps[t][0], join(x, steps[t][1])) for t, x in steps]
    return q, value


def exact(pair):
    assert type(pair) is tuple and len(pair) == 2
    state, value = pair
    assert type(state) is int and type(value) is Opaque
    assert type(value.value) is tuple and all(type(x) is int for x in value.value)
    return state, value.value


def mixed(base, seed, states, width):
    rng = Random(seed)
    pick = rng.randrange
    n = 317
    data = [Opaque(pick(1, 20)) for _ in range(n)]
    ops = callbacks(states)
    args = dict(width=width, states=states)
    left = make(base, tuple(data), *ops, **args)
    right = base(tuple(data), *ops, **args)
    other = make(base, tuple(data), *ops, **args)
    original = exact(ops[0](tuple(data), 0, 0))
    saved = []

    def check(expected, actual, baseline):
        answer = exact(expected)
        assert answer == exact(actual) == exact(baseline)
        saved.append((answer, actual))

    def query(lo, hi, q=0):
        v = ops[0](tuple(data[lo:hi]), lo, q) if lo < hi else (q, ops[2])
        check(v, left.query(lo, hi, q), right.query(lo, hi, q))

    def repeat(i, count, q=0):
        v = reference_repeat(data, ops, states, i, count, q)
        check(v, left.repeat(i, count, q), right.repeat(i, count, q))

    def change(positions):
        edits = tuple((i, Opaque(pick(25))) for i in positions)
        assert left.replace(edits) is None and right.replace(edits) is None
        for i, value in edits:
            data[i] = value

    query(0, 0)
    query(n, n)
    query(0, n)
    for _ in range(55):
        lo = pick(n)
        query(lo, pick(lo, n + 1), pick(states))
    query(5, n - 7)
    for i in (5, 6, 5, 7, n - 8, 130, 129, 130):
        change((i, i))
        repeat(i, 7, pick(states))
        query(5, n - 7)
    for i in range(20):
        change((i + 6, n - 10 - i))
        query(5, n - 7)
    for count in (0, 1, 2, 4, 5, 17, 1 << 31, (1 << 63) - 1):
        for q in range(states):
            repeat(53, count, q)
    change((1, 53, 53, 1))
    repeat(53, (1 << 63) - 1)
    for _ in range(140):
        op = pick(10)
        if op < 4:
            lo = pick(n + 1)
            query(lo, pick(lo, n + 1), pick(states))
        elif op < 7:
            repeat(pick(9), pick(80), pick(states))
        elif op < 9:
            change(tuple(pick(n) for _ in range(pick(15))))
            query(0, n, pick(states))
        else:
            assert left.clear() is None and right.clear() is None
    change(tuple(range(n)))
    query(0, n)
    assert exact(other.query(0, n)) == original
    del left, right, other
    assert all(exact(pair) == result for result, pair in saved)


def boundaries(base):
    def no_value(piece, offset, state):
        return state, None

    def join(a, b):
        assert a is b is None
        return None

    empty = make(base, (), no_value, join, None, states=5)
    assert empty.query(0, 0, 3) == (3, None)
    assert empty.replace(()) is None and empty.clear() is None
    items = (None,) * 300
    engine = make(base, items, no_value, join, None, width=9)
    for i in range(1200):
        assert engine.query(i % 60, 300 - i // 60) == (0, None)
    for i in range(150):
        assert engine.repeat(i, (1 << 63) - 1) == (0, None)
    assert engine.replace(((0, None), (1, False), (1, 0))) is None
    assert engine.clear() is None

    def tags(piece, offset, q):
        return q, tuple((offset + i, type(x).__name__) for i, x in enumerate(piece))

    tagged = make(base, (False, 0), tags, tuple.__add__, ())
    before = tagged.repeat(1, 6)
    assert tagged.replace(((1, True), (1, False), (0, 0))) is None
    assert tagged.repeat(1, 6) == (0, ((1, "bool"),) * 6)
    assert tagged.query(0, 2) == (0, ((0, "int"), (1, "bool")))
    assert before == (0, ((1, "int"),) * 6)


def branching(base):
    # Two tails enter the same cycle at different points. A third path is disjoint.
    graph = (1, 2, 3, 4, 5, 6, 7, 3, 9, 5, 11, 12, 10)

    def scan(piece, offset, q):
        result = bytearray()
        for _ in piece:
            result.append(q)
            q = graph[q]
        return q, bytes(result)

    args = (None,), scan, bytes.__add__, b""
    engine = make(base, *args, states=len(graph))
    original = base(*args, states=len(graph))
    for start in (0, 8, 10, *range(len(graph))):
        for count in (71, 1, 2, 4, 5, 6, 7, 8, 9, 11, 25):
            expected = scan((None,) * count, 0, start)
            assert expected == original.repeat(0, count, start) == engine.repeat(0, count, start)


def counts(base, mode, candidate):
    work = [0, 0, 0]

    def scan(piece, offset, q):
        work[0] += 1
        work[1] += len(piece)
        return (q + sum(piece)) % states, sum(piece) + offset * len(piece) + len(piece)*(len(piece)-1)//2

    def join(a, b):
        work[2] += 1
        return a + b

    states = 31 if mode == "cycle" else (3 if mode == "moving" else 1)
    n = 4096
    items = (1,) * n
    factory = make if candidate else lambda cls, *a, **kw: cls(*a, **kw)
    engine = factory(base, items, scan, join, 0, width=64, states=states)
    if mode == "cycle":
        answers = [engine.repeat(7, (1 << 50) + 19)]
    elif mode == "cuts":
        answers = [engine.query(a * 64, n - b * 64) for a in range(16) for b in range(16)]
    elif mode == "hot":
        answers = [engine.query(0, n)]
        for i in range(48):
            engine.replace(((n // 2 + i % 7, i + 2),))
            answers.append(engine.query(0, n))
    elif mode == "moving":
        answers = [engine.query(i, n - i) for i in range(16)]
    else:
        answers = [engine.query(0, n), engine.query(1, n - 1)]
    return answers, tuple(work)


def main(path):
    spec = spec_from_file_location("reviewed_interval", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    base = target.Interval
    for seed in (1, 2):
        for states, width in ((1, 1), (1, 17), (1, 512), (11, 16)):
            mixed(base, seed, states, width)
    boundaries(base)
    branching(base)
    print("work units: scan calls, input positions, joins")
    for name in ("cuts", "hot", "cycle", "moving", "adverse"):
        expected, baseline = counts(base, name, False)
        actual, tested = counts(base, name, True)
        assert expected == actual
        print(name, len(actual), baseline, tested)
    print("Checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
