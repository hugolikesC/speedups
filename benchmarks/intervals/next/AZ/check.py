"""Run with the path of the reference interval.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside a callback")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def check_edits(base, seed, n, width, states):
    rng = Random(seed)
    items = [Box(rng.randrange(19)) for _ in range(n)]
    identity = Box(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        word = []
        for i, x in enumerate(piece, offset):
            word.append((q, i, x.value))
            q = (3 * q + i + x.value) % states
        return q, Box(tuple(word))

    def join(a, b):
        return Box(a.value + b.value)

    data = tuple(items)
    engines = (make(base, data, scan, join, identity, width=width, states=states),
               base(data, scan, join, identity, width=width, states=states))
    saved = []

    def run(repeated, i, j, state):
        expected = []
        q = state
        for k in ([i] * j if repeated else range(i, j)):
            expected.append((q, k, items[k].value))
            q = (3 * q + k + items[k].value) % states
        for engine in engines:
            fn = engine.repeat if repeated else engine.query
            reply = fn(i, j, state)
            assert type(reply) is tuple and len(reply) == 2
            assert type(reply[0]) is int and reply[0] == q
            assert type(reply[1]) is Box and reply[1].value == tuple(expected)
            saved.append((reply, q, tuple(expected)))

    def change(edits):
        for engine in engines:
            assert engine.replace(edits) is None
        for i, value in edits:
            items[i] = value

    change(())
    run(False, 0, n, 0)
    if n <= 16:
        for i in range(n + 1):
            for j in range(i, n + 1):
                run(False, i, j, rng.randrange(states))
    if n:
        run(True, n - 1, 12, 0)
        change(((n - 1, Box(17)), (0, items[0]), (n - 1, Box(42))))
        run(True, n - 1, 12, 0)
        run(False, 0, n, 0)
        for i in (0, n // 2, n - 1):
            for j in range(5):
                item = Box(10 * i + j)
                change(((i, Box(41)), (i, item)))
                run(False, 0, n, 0)
                change(((i, item),))
                run(False, i // 2, n, 0)
                run(True, i, j + 1, 0)
        for step in range(100):
            q = rng.randrange(states)
            if step in (29, 74):
                for engine in engines:
                    assert engine.clear() is None
            if step in (15, 33, 76, 81):
                change(tuple((rng.randrange(n), Box(rng.randrange(20)))
                             for _ in range(step % 9 + 1)))
            if step % 4:
                lo = rng.randrange(n + 1)
                run(False, lo, rng.randrange(lo, n + 1), q)
            else:
                run(True, rng.randrange(n), rng.randrange(60), q)
    del engines
    for pair, q, word in saved:
        assert pair[0] == q and pair[1].value == word


def check_cycles(base):
    # A tail reaches a three-state cycle. Other states share portions of the
    # tail or have separate cycles. Each step permutes three output labels.
    edges = (1, 2, 3, 4, 2, 0, 5, 7, 9, 8, 3)
    labels = ((1, 0, 2), (1, 2, 0), (2, 1, 0))
    unit = (0, 1, 2)

    def join(a, b):
        return tuple(b[i] for i in a)

    def scan(piece, offset, q):
        word = unit
        for j, _ in enumerate(piece, offset):
            word = join(word, labels[(j + q) % 3])
            q = edges[q]
        return q, word

    def all_states(n):
        # Independently double full maps. Accumulate each start separately.
        power = [(edges[q], labels[(1 + q) % 3]) for q in range(len(edges))]
        answer = [(q, unit) for q in range(len(edges))]
        while n:
            if n & 1:
                answer = [(power[q][0], join(word, power[q][1])) for q, word in answer]
            power = [(power[q][0], join(word, power[q][1])) for q, word in power]
            n >>= 1
        return answer

    engine = make(base, (None, None), scan, join, unit, states=len(edges))
    for count in (0, 1, 3, 7, (1 << 63) - 1, 5, 2, 10**12, *range(10, 45)):
        expected = all_states(count)
        for q in (6, 4, 9, 0, 2, 5, 7, 3, 1, 8, 10):
            answer = engine.repeat(1, count, q)
            assert type(answer) is tuple and type(answer[0]) is int
            assert type(answer[1]) is tuple and all(type(x) is int for x in answer[1])
            assert answer == expected[q]


def check_storage(base):
    values = tuple(range(1031))
    engine = make(base, values, lambda p, i, q: (q, sum(p)), int.__add__, 0, width=1)
    for size in (1024, 512, 256, 128, 64, 32, 16):
        for i in range(0, 1024, size):
            assert engine.query(i, i + size) == (0, sum(values[i:i + size]))
    for i in range(310):
        assert engine.query(i, i + 8) == (0, 8 * i + 28)
        assert engine.repeat(i, 10**6) == (0, i * 10**6)
    assert engine.replace(((1, 3), (1, -1), (1029, 0))) is None
    assert engine.query(0, 1031) == (0, sum(values) - 2 - 1029)
    edges = make(base, values, lambda p, i, q: (q, sum(p)), int.__add__, 0, width=3)
    for i in range(825):
        assert edges.query(i, i + 193) == (0, 193 * (i + 96))
    edges.replace(((810, -7), (1029, 35)))
    assert edges.query(793, 986) == (0, 193 * 889 - 817)
    null = make(base, ((),) * 38, lambda p, i, q: (q, None), lambda a, b: None,
                None, width=2)
    for i in range(12):
        assert null.query(i, 37) == null.repeat(i, 999) == (0, None)


def counts(base):
    for name in ("crossing", "unaligned", "one query", "local edits", "long cycle"):
        for method in (base, make):
            cost = [0, 0, 0]
            states = 31 if name == "long cycle" else 1

            def scan(piece, offset, q):
                cost[0] += 1
                cost[1] += len(piece)
                return (q + len(piece)) % states, len(piece)

            def join(a, b):
                cost[2] += 1
                return a + b

            args = ((0,) * 512, scan, join, 0)
            kwargs = dict(width=8, states=states)
            obj = method(*args, **kwargs) if method is base else method(base, *args, **kwargs)
            if name == "long cycle":
                count = (1 << 42) - 1
                assert obj.repeat(0, count) == (count % 31, count)
            elif name == "one query":
                assert obj.query(0, 512) == (0, 512)
            elif name == "local edits":
                assert obj.query(0, 512) == (0, 512)
                for j in range(64):
                    obj.replace(((240 + j % 8, j + 1),))
                    assert obj.query(0, 512) == (0, 512)
            else:
                inset = int(name == "unaligned")
                for lo in range(16):
                    for hi in range(49, 65):
                        assert obj.query(8 * lo + inset, 8 * hi - inset) == (
                            0, 8 * (hi - lo) - 2 * inset)
            print(name, method.__name__, "scans, positions, joins", *cost)


def main(path):
    spec = spec_from_file_location("reference", path)
    ref = module_from_spec(spec)
    spec.loader.exec_module(ref)
    base = ref.Interval
    for seed in (1, 2):
        for n, width, states in ((0, 2, 1), (1, 7, 2), (15, 1, 1), (16, 4, 1),
                                 (13, 3, 4), (119, 7, 1), (141, 5, 7), (52, 100, 1)):
            check_edits(base, seed, n, width, states)
    check_cycles(base)
    check_storage(base)
    counts(base)
    print("All interval checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
