"""Pass a trusted interval.py path to compare complete results and callback counts."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __iter__ = __getitem__ = __len__ = forbidden


def box(value):
    return Box((value,))


def read(value):
    assert type(value) is Box
    return tuple.__getitem__(value, 0)


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    path = []
    for i, item in enumerate(piece, offset):
        label, targets = read(item)
        path.append((label, i, state))
        state = targets[state]
    return state, box(tuple(path))


def join(a, b):
    return box(read(a) + read(b))


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == 2 and type(reply[0]) is int
    assert reply[0] == expected[0] and read(reply[1]) == expected[1]


def exercise(base, states, width, size, seed):
    rng = Random(seed)
    draw = rng.randrange
    items = [box((i, tuple(draw(states) for _ in range(states)))) for i in range(size)]
    if items:
        items[-1] = items[0]  # The same object occurs at two absolute offsets.
    identity = box(())
    args = (tuple(items), scan, join, identity)
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    saved = []
    for turn in range(240):
        state = draw(states)
        if turn % 43 == 0:
            for engine in engines:
                assert engine.clear() is None
        if turn % 13 == 6 and items:
            p = draw(size)
            new = box((-turn, tuple(draw(states) for _ in range(states))))
            changes = ((p, items[0]), (p, new))
            if turn % 3 == 0:
                changes += tuple((j, items[j // 2]) for j in range(0, size, 2))
            for engine in engines:
                assert engine.replace(changes) is None
            for i, value in changes:
                items[i] = value
        if items and turn % 4 in (0, 1):
            p = draw(size) if turn % 4 else 0
            count = draw(4 * states + 17)
            op, arguments = "repeat", (p, count, state)
            visits = [p] * count
        else:
            lo, hi = sorted((draw(size + 1), draw(size + 1)))
            if turn % 4 == 2:
                lo, hi = 0, size
            op, arguments = "query", (lo, hi, state)
            visits = range(lo, hi)
        path = []
        for i in visits:
            label, targets = read(items[i])
            path.append((label, i, state))
            state = targets[state]
        expected = state, tuple(path)
        for engine in engines:
            reply = getattr(engine, op)(*arguments)
            if not path:
                assert reply[1] is identity
            verify(reply, expected)
            saved.append((reply, expected))
    for engine in engines:
        assert engine.replace(()) is None
        assert engine.clear() is None
    return saved


def routes(base):
    # A tail, an odd cycle, a second entrance, a fixed point and a two-cycle.
    targets = (1, 2, 3, 4, 2, 1, 5, 7, 9, 8)
    item = box((42, targets))
    engines = [make(base, (item, item), scan, join, box(()), states=10) for _ in range(2)]
    for s in (0, 4, 6, 8, 7, 2, 3, 9, 1, 5):
        for count in (67, 10, 1, 2, 3, 4, 9, 17, 0, 65):
            state, path = s, []
            for _ in range(count):
                path.append((42, 1, state))
                state = targets[state]
            for engine in engines:
                verify(engine.repeat(1, count, s), (state, tuple(path)))
    engines[0].replace(((1, box((23, (0,) * 10))),))
    assert engines[0].repeat(1, 31, 8)[0] == 0
    assert engines[1].repeat(1, 31, 8)[0] == 9
    engine = make(base, (box(0),), lambda p, i, s: (1 - s, None),
                  lambda a, b: None, None, states=2)
    assert engine.repeat(0, 0, 1) == (1, None)
    for n in (2**63 - 1, 2**62, 23, 12):
        assert engine.repeat(0, n) == (n % 2, None)


def cycle_cost(base, size, count, candidate):
    # Noncommutative summary of a stream: length, sum, first moment.
    # These test counters have no influence on either callback result.
    calls = [0, 0]

    def step(piece, offset, s):
        assert len(piece) == 1 and offset == 1
        calls[0] += 1
        return (s + 1) % size, (1, 3 * s - 19, 0)

    def combine(a, b):
        calls[1] += 1
        return a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[0] * b[1]

    args = ((None, None), step, combine, (0, 0, 0))
    engine = make(base, *args, states=size) if candidate else base(*args, states=size)
    expected_sweep = []
    for s in range(size):
        q, r = divmod(count, size)
        values = [3 * ((s + j) % size) - 19 for j in range(size)]
        total = q * sum(values) + sum(values[:r])
        moment = q * sum(j * x for j, x in enumerate(values))
        moment += size * q * (q - 1) // 2 * sum(values)
        moment += sum((q * size + j) * x for j, x in enumerate(values[:r]))
        expected = (s + count) % size, (count, total, moment)
        assert engine.repeat(1, count, s) == expected
        expected_sweep.append(expected)
        if s == 0:
            cold = tuple(calls)
    sweep = tuple(calls)
    for s, expected in enumerate(expected_sweep):
        assert engine.repeat(1, count, s) == expected
    replay = tuple(x - y for x, y in zip(calls, sweep))
    return cold, sweep, replay


def churn(base, candidate):
    # The working set exceeds the position budget. All starts are cold again.
    calls = [0, 0]

    def step(piece, offset, state):
        calls[0] += 1
        return state, offset + read(piece[0])

    def combine(a, b):
        calls[1] += 1
        return a + b

    args = ((box(1),) * 300, step, combine, 0)
    engine = make(base, *args) if candidate else base(*args)
    for _ in range(2):
        for i in range(300):
            assert engine.repeat(i, 1024) == (0, 1024 * (i + 1))
    return tuple(calls)


def main(path):
    spec = spec_from_file_location("interval_reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for config in ((1, 1, 0, 1), (1, 3, 40, 2), (1, 7, 211, 1),
                   (5, 1, 11, 2), (9, 4, 35, 1), (17, 11, 7, 2)):
        for reply, expected in exercise(base, *config):
            verify(reply, expected)
    routes(base)
    print("cycle length, count, method, cold / all starts / additional replay (scans, joins)")
    for size, count in ((31, 2**63 - 1), (64, 64)):
        for candidate in (False, True):
            print(size, count, "candidate" if candidate else "reference",
                  *cycle_cost(base, size, count, candidate))
    print("Two 300-position passes, reference / candidate", churn(base, False), churn(base, True))
    print("Differential and retained-reply checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
