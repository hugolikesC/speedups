"""Use python3 -B check.py /path/to/interval.py with a trusted reference."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = forbidden


class Scan:
    __hash__ = None

    def __init__(self, size):
        self.size = size

    def __call__(self, piece, offset, state):
        assert type(piece) is tuple and piece
        words = []
        for i, (scale, delta, show) in enumerate(piece, offset):
            if show:
                words.append((i, state, delta))
            state = (scale * state + delta + i) % self.size
        return state, Opaque(words) if words else None


class Join:
    __hash__ = None

    def __call__(self, a, b):
        if a is None:
            return b
        if b is None:
            return a
        return Opaque(a + b)


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    state, value = pair
    if value is None:
        return state, None
    assert type(value) is Opaque
    return state, tuple(value)


def oracle(data, positions, state, modulus):
    text = []
    for index in positions:
        mult, bias, visible = data[index]
        if visible:
            text.append((index, state, bias))
        state = (state * mult + index + bias) % modulus
    return state, tuple(text) if text else None


def mixed(base, seed, size, width, states):
    rng = Random(seed)

    def item():
        return Opaque((rng.randrange(4), rng.randrange(-7, 8), rng.randrange(3)))

    source = tuple(item() for _ in range(size))
    model = list(source)
    scan, join = Scan(states), Join()
    opts = dict(width=width, states=states)
    engine = make(base, source, scan, join, None, **opts)
    reference = base(source, scan, join, None, **opts)
    other = make(base, source, scan, join, None, **opts)
    saved = []
    for i in range(160):
        state = rng.randrange(states)
        if i in (53, 113):
            assert engine.clear() is reference.clear() is None
        if size and i % 11 == 7:
            a, b = rng.randrange(size), rng.randrange(size)
            edits = ((a, item()), (b, model[b]), (a, item()))
            if i == 62:
                edits = tuple((j, item()) for j in range(size))
            for j, value in edits:
                model[j] = value
            assert engine.replace(edits) is reference.replace(edits) is None
        if size and i % 3 == 1:
            pos = rng.randrange(size)
            n = rng.randrange(80)
            if i % 5:
                pos = 0
            expected = oracle(model, (pos,) * n, state, states)
            actual = engine.repeat(pos, n, state)
            control = reference.repeat(pos, n, state)
        else:
            lo, hi = sorted((rng.randrange(size + 1), rng.randrange(size + 1)))
            if i % 4 == 0:
                lo, hi = 0, size
            expected = oracle(model, range(lo, hi), state, states)
            actual = engine.query(lo, hi, state)
            control = reference.query(lo, hi, state)
        assert unpack(actual) == unpack(control) == expected
        assert unpack(other.query(0, size, state)) == oracle(source, range(size), state, states)
        saved.append((actual, expected))
    assert engine.replace(()) is None
    del engine
    assert all(unpack(answer) == wanted for answer, wanted in saved)


def exhaustive(base):
    # Exercise both partial edges, clipped leaves and repeated changes.
    values = tuple(Opaque((1, i, int(i % 4 != 1))) for i in range(19))
    for width in (1, 2, 3, 4, 5, 32):
        engine = make(base, values, Scan(1), Join(), None, width=width)
        data = list(values)
        for pos in (None, 18, 0, 9):
            if pos is not None:
                data[pos] = Opaque((1, -pos, 1))
                engine.replace(((pos, data[pos]),))
            for lo in range(20):
                for hi in range(lo, 20):
                    assert unpack(engine.query(lo, hi)) == oracle(data, range(lo, hi), 0, 1)

    # Noncommuting words through a transient and rotated cycle, plus silent steps.
    for mult, shift, mod in ((2, 1, 12), (1, 1, 13), (0, 2, 7), (3, 2, 16)):
        data = (Opaque((mult, shift, 1)), Opaque((1, 1, 0)))
        engine = make(base, data, Scan(mod), Join(), None, states=mod)
        for initial in range(mod):
            for length in (0, 1, 7, 8, 9, 10, 23, 110, 107, 45, 43, 127, 130, 3, 90):
                for index in (0, 1):
                    expected = oracle(data, (index,) * length, initial, mod)
                    assert unpack(engine.repeat(index, length, initial)) == expected
        engine.clear()
        assert unpack(engine.repeat(0, 37)) == oracle(data, (0,) * 37, 0, mod)


def admission(base):
    # None denotes odd parity, distinct from the even identity False.
    scans = []

    def scan(piece, offset, state):
        scans.append((offset, len(piece)))
        return 0, None if sum(piece) % 2 else False

    def join(a, b):
        return None if (a is None) != (b is None) else False

    engine = make(base, (1,) * 64, scan, join, False, width=4)
    assert engine.query(0, 64)[1] is False
    assert engine.query(0, 64)[1] is False
    assert scans == [(0, 64)]
    engine.replace(((5, 0),))
    scans.clear()
    assert engine.query(0, 64)[1] is None and len(scans) == 16
    engine.replace(((5, 1), (5, 2), (5, 3)))
    scans.clear()
    assert engine.query(0, 64)[1] is False and scans == [(4, 4)]
    engine.replace(tuple((i, 0) for i in range(0, 64, 4)))
    scans.clear()
    assert engine.query(0, 64)[1] is False and scans == [(0, 64)]

    engine = make(base, (1,) * 135, scan, join, False)
    n = (1 << 63) - 1
    for index in range(135):
        assert engine.repeat(index, n)[1] is None
        assert engine.repeat(index, n - 1)[1] is False
    assert engine.repeat(0, n)[1] is None
    engine.replace(((0, 0),))
    assert engine.repeat(0, n)[1] is False
    assert engine.repeat(0, 0)[1] is False


def counts(base, candidate, steps, count, starts):
    work = [0, 0]

    def scan(piece, offset, state):
        work[0] += len(piece)
        total = 0
        for index, x in enumerate(piece, offset):
            total += state + index + x
            state = (state + 1) % steps
        return state, total

    def join(x, y):
        work[1] += 1
        return x + y

    args = ((4, -9), scan, join, 0)
    engine = make(base, *args, states=steps) if candidate else base(*args, states=steps)
    for s in starts:
        turns, tail = divmod(count, steps)
        cost = turns * (steps * (steps - 1) // 2 - 8 * steps)
        cost += sum((s + j) % steps - 8 for j in range(tail))
        answer = engine.repeat(1, count, s)
        assert answer == ((s + count) % steps, cost)
        assert type(answer[0]) is type(answer[1]) is int
    return tuple(work)


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    exhaustive(base)
    admission(base)
    for seed in (1, 2):
        for n, w, s in ((0, 1, 1), (1, 2, 4), (39, 3, 1), (42, 5, 11), (40, 1, 32)):
            mixed(base, seed, n, w, s)
    for name, steps, n, starts in (
        ("cold", 31, (1 << 63) - 1, (0,)),
        ("rotations", 31, (1 << 63) - 1, tuple(range(31))),
        ("retries", 31, (1 << 63) - 1, (0,) * 16),
        ("short self-loop", 1, 8, (0,)),
    ):
        before = counts(base, False, steps, n, starts)
        after = counts(base, True, steps, n, starts)
        print(name, "reference and candidate (items, joins)", before, after)
    print("checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
