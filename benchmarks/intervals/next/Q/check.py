"""Run with the path to the trusted reference interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from candidate import _Products, make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used by evaluator")

    __setattr__ = __delattr__ = __bool__ = __repr__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


def same(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and pair[0] == expected[0]
    if type(expected[1]) is Box:
        assert type(pair[1]) is Box and pair[1].value == expected[1].value
    else:
        assert type(pair[1]) is type(expected[1]) and pair[1] == expected[1]


def finite_products():
    # Every associative multiplication on three labelled elements.
    labels = range(3)
    boxes = tuple(Box(i) for i in labels)
    tables = 0
    for op in product(labels, repeat=9):
        if any(op[3 * op[3 * a + b] + c] != op[3 * a + op[3 * b + c]]
               for a, b, c in product(labels, repeat=3)):
            continue
        tables += 1

        def merge(a, b):
            return boxes[op[3 * a.value + b.value]]

        for word in product(labels, repeat=4):
            table = _Products([boxes[x] for x in word], merge)
            for start in range(4):
                folded = word[start]
                for end in range(start, 4):
                    if end > start:
                        folded = op[3 * folded + word[end]]
                    assert table.get(start, end + 1) is boxes[folded]
    print("Associative tables checked", tables)


def ordered(base, states, width, seed):
    """Ordered affine maps with offsets and a state-dependent coefficient."""
    rng = Random(seed)
    unit = Box((1, 0))
    modulus = 65521

    def join(left, right):
        a, b = left.value
        c, d = right.value
        return Box((a * c % modulus, (b * c + d) % modulus))

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        a, b = 1, 0
        for i, token in enumerate(piece, offset):
            x = token.value
            c, d = 2 + (q + x) % 7, i * 11 + q - x
            a, b = a * c % modulus, (b * c + d) % modulus
            q = (i + x + (q if x else 0)) % states
        return q, Box((a, b))

    n = 97
    data = [Box(rng.randrange(-4, 5)) for _ in range(n)]
    args = tuple(data), scan, join, unit
    stock = base(*args, width=width, states=states)
    trial = make(base, *args, width=width, states=states)
    saved = []
    for turn in range(140):
        if turn in (52, 113):
            assert trial.clear() is stock.clear() is None
        if turn % 13 == 9:
            p = rng.randrange(n)
            edits = ((p, Box(7)), (rng.randrange(n), Box(0)), (p, Box(-2)))
            for i, obj in edits:
                data[i] = obj
            assert trial.replace(edits) is stock.replace(edits) is None
        q = rng.randrange(states)
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        if turn % 4 == 0:
            lo, hi = 0, n
        elif turn % 11 == 0:
            hi = lo
        expected = scan(tuple(data[lo:hi]), lo, q) if lo < hi else (q, unit)
        result = trial.query(lo, hi, q)
        same(result, expected)
        same(stock.query(lo, hi, q), expected)
        saved.append((result, expected))
        idx = rng.randrange(n)
        count = (1 << 63) - 1 if turn % 37 == 0 else rng.randrange(40)
        expected = stock.repeat(idx, count, q)
        if count <= 40:
            out, acc = q, unit
            for _ in range(count):
                out, part = scan((data[idx],), idx, out)
                acc = join(acc, part)
            same(expected, (out, acc))
        result = trial.repeat(idx, count, q)
        same(result, expected)
        saved.append((result, expected))
    for result, expected in saved:
        same(result, expected)


def selectors(base):
    """Check ties, both extremal stack shapes, and transitions to new results."""
    for seq in (tuple(range(24)), tuple(reversed(range(24))), (3, 1, 0, 1) * 6):
        items = tuple(Box((x, i)) for i, x in enumerate(seq))

        def winner(a, b):
            if a is None:
                return b
            return a if b is None or a.value[0] <= b.value[0] else b

        def minimum(piece, offset, state):
            return state, min(piece, key=lambda token: token.value[0])

        index = make(base, items, minimum, winner, None, width=1)
        for hi in range(len(items), -1, -1):
            for lo in range(hi + 1):
                expected = minimum(items[lo:hi], lo, 0) if lo < hi else (0, None)
                same(index.query(lo, hi), expected)

    # Retain only the suffix starting at the last reset. Almost all joins
    # select an operand until two non-reset items must both survive.
    items = tuple(Box((i not in (12, 13, 22), (i,))) for i in range(27))

    def compose(a, b):
        if a is None or (b is not None and b.value[0]):
            return b
        if b is None:
            return a
        return Box((a.value[0], a.value[1] + b.value[1]))

    def suffix(piece, offset, state):
        acc = None
        for token in piece:
            acc = compose(acc, token)
        return state, acc

    index = make(base, items, suffix, compose, None, width=1)
    for hi in range(len(items), 0, -1):
        for lo in range(hi):
            same(index.query(lo, hi), suffix(items[lo:hi], lo, 0))


def edges(base):
    empty = make(base, (), lambda *_: 1 / 0, lambda *_: 1 / 0, None, states=3)
    same(empty.query(0, 0, 2), (2, None))
    assert empty.replace(()) is empty.clear() is None
    unit = Box(None)
    data = (0, False, 0.0, b"", "", (), None) * 5
    last = make(base, data, lambda xs, i, s: (s, xs[-1]),
                lambda x, y: x if type(y) is Box else y, unit, width=3)
    for end in range(1, len(data) + 1):
        same(last.query(0, end), (0, data[end - 1]))
    for value in (0, False, None, 0.0):
        assert last.replace(((3, 7), (3, value))) is None
        same(last.query(0, 4), (0, value))
        same(last.repeat(3, 2**63 - 1), (0, value))

    def steps(piece, offset, state):
        amount = sum((i + 1) * x for i, x in enumerate(piece, offset))
        return (state + amount) % 11, amount

    a = make(base, (-6, 2), steps, int.__add__, 0, states=11)
    b = make(base, (-6, 2), steps, int.__add__, 0, states=11)
    count = 2**63 - 1
    for x in (0, -5, 2**130, 9):
        a.replace(((1, x),))
        amount = 2 * x * count
        same(a.repeat(1, count, 10), ((10 + amount) % 11, amount))
        same(b.repeat(1, count, 10), ((10 + 4 * count) % 11, 4 * count))


def boundaries(base):
    # Multiple pages, partial final page, a state that cannot converge,
    # edits on either side of a boundary and sparse or dense root repairs.
    n = 2111
    for states in (1, 3):
        values = list(range(n))

        def inspect(xs, offset, state):
            result = 0
            for pos, x in enumerate(xs, offset):
                result += (pos + 1) * (x - state)
                state = (state + 1) % states
            return state, result

        engine = make(base, tuple(values), inspect, int.__add__, 0, width=8, states=states)
        for updates in ((), ((1024, -1), (1023, -3)), tuple((i, -i) for i in range(0, n, 8))):
            engine.replace(updates)
            for i, x in updates:
                values[i] = x
            for lo, hi in ((0, n - 1), (1, n), (0, n), (1023, 1025), (1024, 2048),
                           (1, 2049), (2047, n), (2048, n), (600, 2085)):
                for state in range(states):
                    same(engine.query(lo, hi, state), inspect(values[lo:hi], lo, state))


def diagnostic(base, use_trial, selector, windows):
    # Counters observe callback work only. Neither affects a reply.
    seen = [0, 0, 0]
    rng = Random(1)
    data = tuple(Box(rng.randrange(300)) for _ in range(4096))

    def scan(piece, offset, state):
        seen[0] += len(piece)
        seen[1] += 1
        if selector:
            return state, min(piece, key=lambda x: x.value)
        return state, Box(sum(x.value for x in piece))

    def join(a, b):
        seen[2] += 1
        if a is None:
            return b
        if b is None:
            return a
        if selector:
            return a if a.value <= b.value else b
        return Box(a.value + b.value)

    args = data, scan, join, None if selector else Box(0)
    index = make(base, *args) if use_trial else base(*args)
    for lo, hi in windows:
        result = index.query(lo, hi)
        parts = data[lo:hi]
        if selector:
            assert result[1] is min(parts, key=lambda x: x.value)
        else:
            assert result[1].value == sum(x.value for x in parts)
    return tuple(seen)


def check(base):
    finite_products()
    for states in (1, 5):
        for width in (1, 9, 24, 128):
            ordered(base, states, width, 1 if states == 1 else 2)
    selectors(base)
    edges(base)
    boundaries(base)
    moving = [(i, 3585 + (13 * i % 512)) for i in range(256)]
    grid = [(17 + i, 4017 + j) for i in range(16) for j in range(16)]
    growing = [(1024 - i, 3072 + i) for i in range(256)]
    print("Callback inputs, scans, joins")
    for name, select, windows in (("moving selection", True, moving), ("moving sum", False, moving),
                                  ("grid selection", True, grid), ("growing sum", False, growing),
                                  ("cold sum", False, moving[:2])):
        before = diagnostic(base, False, select, windows)
        after = diagnostic(base, True, select, windows)
        print(name, len(windows), "reference", before, "candidate", after)
    print("All interval checks passed.")


if __name__ == "__main__":
    if len(argv) != 2:
        raise SystemExit("Supply the path to the trusted interval.py")
    spec = spec_from_file_location("reference_interval", argv[1])
    reference = module_from_spec(spec)
    spec.loader.exec_module(reference)
    check(reference.Interval)
