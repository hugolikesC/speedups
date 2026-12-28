"""Differential checks. Pass the reference interval.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Unhashable, immutable and deliberately unsuitable as a cache key."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __bool__ = __setattr__ = __delattr__ = forbidden


def traces(base, n, width, states):
    rng = Random(1)
    items = tuple(Box(i % 7) for i in range(n))
    live = list(items)
    identity = Box(())

    def scan(piece, at, q):
        assert type(piece) is tuple and piece
        result = []
        for i, item in enumerate(piece, at):
            result.append((i, item.value, q))
            q = (2 * q + i + item.value) % states
        return q, Box(tuple(result))

    def join(a, b):
        return Box(a.value + b.value)

    args = items, scan, join, identity
    reference = base(*args, width=width, states=states)
    engine = make(base, *args, width=width, states=states)
    saved = []

    def verify(method, a, b, q):
        expected = []
        out = q
        indices = range(a, b) if method == "query" else (a,) * b
        for i in indices:
            v = live[i].value
            expected.append((i, v, out))
            out = (out + out + v + i) % states
        for view in (reference, engine):
            pair = getattr(view, method)(a, b, q)
            assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
            assert type(pair[1]) is Box and pair[0] == out
            assert pair[1].value == tuple(expected)
            if not expected:
                assert pair[1] is identity
        saved.append((pair, out, tuple(expected)))

    def change(edits):
        for i, x in edits:
            live[i] = x
        assert engine.replace(edits) is None
        assert reference.replace(edits) is None

    verify("query", 0, n, 0)
    change(())
    if n:
        for j in range(14):
            i = n // 3
            if j >= 7:
                i = (i + j) % n
            change(((i, Box(42)), (i, Box(j)), (n - 1, Box(j + 1))))
            verify("query", 0, n, j % states)
            verify("query", i, n, 0)
            verify("repeat", i, 9 + j, 0)
        change(tuple((i, Box(i % 5)) for i in range(n)))

    for _ in range(110):
        op = rng.randrange(10)
        q = rng.randrange(states)
        if op <= 4 or not n:
            a = rng.randrange(n + 1)
            b = rng.randrange(a, n + 1)
            verify("query", a, b, q)
        elif op <= 6:
            verify("repeat", rng.randrange(n), rng.randrange(55), q)
        elif op == 7:
            assert engine.clear() is reference.clear() is None
        else:
            change(tuple((rng.randrange(n), Box(rng.randrange(11)))
                         for _ in range(rng.randrange(8))))
        verify("query", 0, n, q)
    for a in range(min(n, 12) + 1):
        for b in range(a, min(n, 12) + 1):
            verify("query", a, b, a % states)
    del engine, reference
    assert all(q == pair[0] and pair[1].value == values for pair, q, values in saved)


def stationary(base):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and state == 0
        return state, Box(tuple((i, x.value) for i, x in enumerate(piece, offset)))

    def join(x, y):
        return Box(x.value + y.value)

    for n, width in ((53, 1), (53, 4), (65, 8), (513, 1)):
        items = tuple(Box(j) for j in range(n))
        truth = tuple((j, j) for j in range(n))
        ref = base(items, scan, join, Box(()), width=width)
        view = make(base, items, scan, join, Box(()), width=width)
        if n < 100:
            spans = ((a, b) for b in range(n + 1) for a in range(b + 1))
        else:
            spans = ((a, a + w) for w in (4, 8, 16, 32, 64, 128, 256)
                     for a in range(0, n - w + 1, w))
        for a, b in spans:
            ans = view.query(a, b)
            assert ans[0] == 0 and ans[1].value == ref.query(a, b)[1].value == truth[a:b]
        view.replace(((n // 2, Box(-1)),))
        updated = list(truth)
        updated[n // 2] = n // 2, -1
        assert view.query(1, n)[1].value == tuple(updated[1:])


def immense(base):
    # Permutations compose in order. The oracle enumerates the joint orbit
    # of the control state AND the entire contribution, which is finite here.
    identity = (0, 1, 2)
    transitions = (1, 2, 3, 4, 5, 6, 4, 7, 8)
    actions = ((1, 0, 2), (1, 2, 0), (0, 2, 1))

    def join(a, b):
        return b[a[0]], b[a[1]], b[a[2]]

    def scan(piece, pos, state):
        result = identity
        for i, x in enumerate(piece, pos):
            result = join(result, actions[(state + i + x) % 3])
            state = transitions[state]
        return state, result

    def exact(q, index, x, count):
        pair = q, identity
        seen, path = {}, []
        while pair not in seen:
            seen[pair] = len(path)
            path.append(pair)
            q, p = pair
            move = actions[(q + index + x) % 3]
            pair = transitions[q], tuple(move[j] for j in p)
        start = seen[pair]
        if count >= len(path):
            count = start + (count - start) % (len(path) - start)
        return path[count]

    opts = (0, 1, 2), scan, join, identity
    other = base(*opts, width=1, states=len(transitions))
    engine = make(base, *opts, width=1, states=len(transitions))
    counts = (0, 1, 3, 2, 7, 99, 1 << 52, (1 << 63) - 1, 9)
    for x in (1, 2, 0):
        for view in (engine, other):
            view.replace(((1, x),))
        for i, value in enumerate((0, x, 2)):
            for q in range(len(transitions)):
                for n in counts:
                    expected = exact(q, i, value, n)
                    assert engine.repeat(i, n, q) == other.repeat(i, n, q) == expected
        engine.clear()

    def single(piece, index, q):
        return 0, piece[0] + index

    # Force the repetition cache through its storage limit.
    engine = make(base, tuple(range(100)), single, int.__add__, 0)
    for i in range(100):
        assert engine.repeat(i, counts[-2]) == (0, 2 * i * counts[-2])


def cycle_counts(base, candidate):
    work = [0, 0]

    def step(piece, index, state):
        work[0] += 1
        return (state + 1) % 31, 1

    def combine(a, b):
        work[1] += 1
        return a + b

    args = ((0,), step, combine, 0)
    v = make(base, *args, states=31) if candidate else base(*args, states=31)
    count = 1 << 60
    assert v.repeat(0, count) == (count % 31, count)
    cold = tuple(work)
    assert v.repeat(0, count) == (count % 31, count)
    return cold, tuple(work)


def counts(base, candidate, pattern):
    meter = [0, 0, 0]

    def scan(piece, offset, state):
        meter[0] += len(piece)
        meter[1] += 1
        return state, sum(piece)

    def join(a, b):
        meter[2] += 1
        return a + b

    data = list(range(4096))
    args = tuple(data), scan, join, 0
    view = make(base, *args, width=64) if candidate else base(*args, width=64)
    assert view.query(0, len(data)) == (0, sum(data))
    cold = tuple(meter)
    for t in range(24):
        positions = pattern(t)
        edits = tuple((p, -1 - t) for p in positions)
        view.replace(edits)
        for i, v in edits:
            data[i] = v
        assert view.query(0, len(data)) == (0, sum(data))
        if t == 1:
            setup = tuple(meter)
    return cold, setup, tuple(meter)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for n, w, states in ((0, 1, 3), (1, 9, 1), (12, 1, 5), (37, 4, 3),
                         (77, 9, 1), (135, 13, 7), (113, 200, 2)):
        traces(base, n, w, states)
    stationary(base)
    immense(base)
    for name, pattern in (("one", lambda t: (1709,)),
                          ("two", lambda t: (17, 3007)),
                          ("moving", lambda t: (1709 + t,)),
                          ("scattered", lambda t: (127 * t,)),
                          ("anchor", lambda t: (33, 1024 + 95 * t))):
        print(name, "reference", counts(base, False, pattern))
        print(name, "candidate", counts(base, True, pattern))
    print("cycle", cycle_counts(base, False), cycle_counts(base, True))
    print("OK")


if __name__ == "__main__":
    main(argv[1])
