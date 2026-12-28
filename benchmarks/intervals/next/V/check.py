"""Differential checks for an editable interval evaluator on valid inputs."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from random import Random
from sys import argv

from candidate import make


class _Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def _reject(self, *args):
        raise AssertionError("observed an opaque object")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = _reject
    __bool__ = __repr__ = _reject


def _trace_test(base, rng, n, width, states):
    def scan(piece, offset, state):
        assert type(piece) is tuple and len(piece) > 0
        history = []
        for i, item in enumerate(piece, offset):
            history.append((i, state, item[0]))
            state = (state * item[0] + i + 1) % states
        return state, _Opaque(history)

    def join(left, right):
        return _Opaque(left + right)

    def flatten(pair):
        assert type(pair) is tuple and type(pair[0]) is int
        assert type(pair[1]) is _Opaque
        return pair[0], tuple(pair[1])

    data = [_Opaque((rng.randrange(10),)) for _ in range(n)]
    args = (tuple(data), scan, join, _Opaque())
    view = make(base, *args, width=width, states=states)
    control = base(*args, width=width, states=states)
    saved = []

    def verify(method, a, b, state, keep=False):
        result = getattr(view, method)(a, b, state)
        other = getattr(control, method)(a, b, state)
        positions = range(a, b) if method == "query" else [a] * b
        expected = []
        for i in positions:
            value = data[i][0]
            expected.append((i, state, value))
            state = (state * value + i + 1) % states
        answer = (state, tuple(expected))
        assert flatten(result) == flatten(other) == answer
        if keep:
            saved.append((result, answer))

    verify("query", 0, n, 0, True)
    if n:
        hot = rng.randrange(n)
        for k in range(110):
            if k in (44, 98):
                assert view.clear() is None and control.clear() is None
            if k % 3 or k < 12:
                size = n if k == 37 else rng.randrange(6)
                positions = [hot, hot] if k < 12 else [rng.randrange(n) for _ in range(size)]
                edits = tuple((i, _Opaque((rng.randrange(10),))) for i in positions)
                assert view.replace(edits) is None and control.replace(edits) is None
                for i, value in edits:
                    data[i] = value
            if k % 4 != 3:
                verify("query", 0, n, rng.randrange(states), k % 7 == 0)
            lo, hi = sorted((rng.randrange(n+1), rng.randrange(n+1)))
            verify("query", lo, hi, rng.randrange(states))
            verify("repeat", hot if k % 2 else rng.randrange(n), rng.randrange(18),
                   rng.randrange(states), k % 13 == 0)
    assert view.replace(()) is None
    del view, control
    for pair, answer in saved:
        assert flatten(pair) == answer


def _all_ranges(base):
    # Also trigger index admission through overlapping partial queries.
    for width in (1, 2, 5, 8):
        items = tuple(range(43))
        def scan(piece, offset, state):
            return state, tuple(i + x for i, x in enumerate(piece, offset))

        index = make(base, items, scan, add, (), width=width)
        for lo in reversed(range(44)):
            for hi in range(lo, 44):
                assert index.query(lo, hi) == (0, tuple(2*i for i in range(lo, hi)))


def _winners(base):
    # Ties retain the earlier operand. Some edited groups change while
    # adjacent ones keep exactly the same object.
    def choose(a, b):
        if a is None:
            return b
        if b is None or a[0] <= b[0]:
            return a
        return b

    def scan(items, offset, state):
        return state, min(items, key=lambda item: item[0])

    rng = Random(2)
    items = [_Opaque((rng.randrange(15), i)) for i in range(259)]
    engine = make(base, tuple(items), scan, choose, None, width=16)
    saved = []
    for k in range(100):
        batch = [(1, _Opaque((k % 5, k)))]
        if k % 7 == 0:
            batch.append((6, _Opaque((0, -k))))
        for _ in range(5):
            pos = rng.randrange(len(items))
            batch.append((pos, _Opaque((rng.randrange(15), k * 300 + pos))))
        engine.replace(tuple(batch))
        for pos, value in batch:
            items[pos] = value
        for lo, hi in ((0, len(items)), (k, k + 137), (17, 258)):
            result = engine.query(lo, hi)
            expected = min(items[lo:hi], key=lambda item: item[0])
            assert result[0] == 0 and result[1] is expected
            saved.append((result, expected))
    del engine
    assert all(pair[1] is expected for pair, expected in saved)


def _powers(base):
    def scan(piece, offset, state):
        total = 0
        for i, v in enumerate(piece, offset):
            total += i + v + state
            state = (state + 1) % 7
        return state, total

    engine = make(base, (10, 30), scan, add, 0, states=7)
    for v in (30, -3, 11):
        engine.replace(((1, 99), (1, v)))
        for q in (3, 0, 6):
            for count in (0, 1, 19, 2**62, 2**63 - 1):
                cycles, rest = divmod(count, 7)
                total = count * (1 + v) + 21 * cycles + sum((q+i) % 7 for i in range(rest))
                assert engine.repeat(1, count, q) == ((q + count) % 7, total)
    engine.clear()
    assert engine.repeat(1, 3) == (3, 39)

    # The first nonempty contribution survives, with a different exit state.
    joins = 0

    def first(left, right):
        nonlocal joins
        joins += 1
        return right if left is None else left

    def emit(piece, offset, state):
        return 1, _Opaque((offset, state, piece[0]))

    engine = make(base, (10, 20), emit, first, None, states=2)
    end, part = engine.repeat(1, 2**62)
    assert end == 1 and tuple(part) == (1, 0, 20) and joins == 1
    engine.replace(((1, -9),))
    end, part = engine.repeat(1, 2**63 - 1, 1)
    assert end == 1 and tuple(part) == (1, 1, -9)


def _adverse(base):
    # One edit at the start changes every boundary, even with identical contributions.
    touched = 0

    def scan(data, offset, state):
        nonlocal touched
        touched += len(data)
        return (state + sum(data)) % 2, None

    view = make(base, (0,) * 513, scan, lambda a, b: None, None, width=32, states=2)
    assert view.query(0, 513) == (0, None)
    for bit in (1, 0, 1, 0):
        touched = 0
        view.replace(((0, bit),))
        assert view.query(0, 513) == (bit, None)
        assert touched == 513


def _count(base, factory):
    # Returning the winning operand by identity permits a local certificate.
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += len(piece)
        work[1] += 1
        return state, _Opaque((min(piece),))

    def join(a, b):
        work[2] += 1
        return a if a[0] <= b[0] else b

    view = factory(base, tuple(range(4096)), scan, join, _Opaque((10**6,)), width=128)
    results = []
    for step in range(17):
        if step:
            view.replace(((104, 5000 + step),))
        state, value = view.query(0, 4096)
        assert state == 0 and value[0] == 0
        results.append(tuple(work))
    return results


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width in ((0, 2), (1, 4), (9, 1), (38, 7), (67, 8), (121, 15)):
            for states in (1, 5):
                _trace_test(base, rng, n, width, states)
    _all_ranges(base)
    _winners(base)
    _powers(base)
    _adverse(base)
    print("Counts for positions, scan calls and joins through jobs 1, 2, 3 and 17")
    for name, factory in (("original", lambda cls, *a, **kw: cls(*a, **kw)),
                          ("candidate", make)):
        counts = _count(base, factory)
        print(name, *counts[:3], counts[-1])
    print("Differential checks passed.")


if __name__ == "__main__":
    main(argv[1])
