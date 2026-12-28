"""Compare valid operations with Interval and with independent ordered replay."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def __setattr__(self, *args):
        raise AssertionError('mutation')

    def __eq__(self, other):
        raise AssertionError('comparison')

    __lt__ = __le__ = __ge__ = __gt__ = __ne__ = __eq__


def mixed(base, width, states, seed):
    rng = Random(seed)
    n = 281
    items = tuple(Box(rng.randrange(13)) for _ in range(n))
    live = list(items)
    empty = Box(())

    def replay(positions, state):
        events = []
        for i in positions:
            x = live[i].value
            events.append((i, state, x))
            state = (state * 3 + i + 2 * x + 1) % states
        return state, tuple(events)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece and type(offset) is int
        assert type(state) is int and 0 <= state < states
        events = []
        for j, item in enumerate(piece, offset):
            events.append((j, state, item.value))
            state = (3 * state + j + 2 * item.value + 1) % states
        return state, Box(tuple(events))

    def join(left, right):
        return Box(left.value + right.value)

    args = (items, scan, join, empty)
    original = base(*args, width=width, states=states)
    candidate = make(base, *args, width=width, states=states)
    separate = make(base, *args, width=width, states=states)
    pristine = separate.query(0, n)[1].value
    saved = []

    def verify(pair, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is Box
        assert (pair[0], pair[1].value) == expected

    for t in range(132):
        if t in (39, 103):
            assert original.clear() is candidate.clear() is None
        if t % 4 == 2:
            i = rng.randrange(n)
            edits = tuple((rng.randrange(n), Box(t)) for _ in range(t % 5))
            edits += ((i, Box(-1)), (i, Box(t + 4)))
            assert original.replace(edits) is candidate.replace(edits) is None
            for j, value in edits:
                live[j] = value
        if t % 17 == 1:
            assert original.replace(()) is candidate.replace(()) is None
        q = rng.randrange(states)
        lo = rng.randrange(n + 1)
        hi = rng.randrange(lo, n + 1)
        for left, right in ((lo, hi), (0, n), (lo, lo), (33, 217)):
            expected = replay(range(left, right), q)
            verify(original.query(left, right, q), expected)
            pair = candidate.query(left, right, q)
            verify(pair, expected)
            if left == right:
                assert pair[1] is empty
            if t % 31 == 0:
                saved.append((pair, expected))
        index, count = t % 7, rng.randrange(93)
        expected = replay([index] * count, q)
        verify(original.repeat(index, count, q), expected)
        verify(candidate.repeat(index, count, q), expected)
    assert separate.query(0, n)[1].value == pristine
    assert candidate.clear() is None
    del candidate
    for pair, expected in saved:
        verify(pair, expected)


def huge(base):
    # Contributions are transformations of three values. Composition is ordered.
    identity = (0, 1, 2)

    def join(left, right):
        return tuple(right[i] for i in left)

    def scan(piece, offset, state):
        product = identity
        for i, x in enumerate(piece, offset):
            op = (1, 0, 2) if state % 3 else (2, 0, 1)
            product = join(product, op)
            state = state + 1 if state < 16 else (x + i) % 12
        return state, product

    def check_power(value, count, q):
        # Independent simultaneous doubling over all states.
        row = [scan((value,), 1, s) for s in range(17)]
        product = identity
        while count:
            if count & 1:
                q, x = row[q]
                product = join(product, x)
            row = [(row[b][0], join(a, row[b][1])) for b, a in row]
            count >>= 1
        return q, product

    args = ((1, 4, 9), scan, join, identity)
    plain = base(*args, states=17)
    fast = make(base, *args, states=17)
    saved = []
    for x in (4, 1, 7):
        edit = ((1, 12), (1, x))
        plain.replace(edit)
        fast.replace(edit)
        for q in (11, 0, 9, 16, 2, 15):
            for count in (0, 1, 3, 7, 19, 100, 2**50 + 63, 2**63 - 1):
                expected = check_power(x, count, q)
                got = fast.repeat(1, count, q)
                assert got == expected == plain.repeat(1, count, q)
                assert type(got) is tuple and type(got[0]) is int
                assert type(got[1]) is tuple and all(type(i) is int for i in got[1])
                saved.append((got, expected))
    fast.clear()
    assert all(got == expected for got, expected in saved)


def counts(factory, states, queries):
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += 1
        work[1] += len(piece)
        return (state + len(piece)) % states, sum(piece)

    def join(a, b):
        work[2] += 1
        return a + b

    engine = factory(tuple(range(128)), scan, join, 0, states=states)
    if queries is None:
        count = 2**60 - 1
        result = engine.repeat(7, count)
        assert result == (count % states, 7 * count)
    elif queries == 'edits':
        replies = []
        for t in range(16):
            engine.replace(((96 + t, -t),))
            for i in range(16):
                pair = engine.query(i, i + 16)
                assert pair == (16 % states, (2*i + 15)*8)
                replies.append(pair)
        result = tuple(replies)
    else:
        result = tuple(engine.query(a, b) for a, b in queries)
        assert all(pair == ((b-a) % states, (a+b-1)*(b-a)//2)
                   for pair, (a, b) in zip(result, queries))
    return result, tuple(work)


def main(path):
    spec = spec_from_file_location('reference_interval', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval

    def fresh(*args, **kwargs):
        return make(base, *args, **kwargs)

    for width, states, seed in ((1, 1, 1), (3, 4, 2), (17, 73, 1), (128, 2, 2)):
        mixed(base, width, states, seed)
    huge(base)
    for factory in (base, fresh):
        null = factory((), lambda p, i, s: (s, None), lambda a, b: None, None)
        assert null.query(0, 0) == (0, None)
        null = factory((1,) * 170, lambda p, i, s: (s, None), lambda a, b: None, None)
        assert null.query(0, 170) == null.repeat(9, 2**63 - 1) == (0, None)
        obj = factory((1,) * 137, lambda p, i, s: (s, sum(p)), int.__add__, 0)
        obj.replace(((130, 2),))
        assert obj.query(60, 87) == (0, 27)
        obj.replace(((64, 3), (64, 5)))
        assert obj.query(60, 87) == (0, 31)

    grid = tuple((a, b) for a in range(12) for b in range(114, 126))
    unique = tuple((a, a + 65) for a in range(64))
    print('scan calls, items scanned, joins')
    for name, states, requests in (('edits', 1, 'edits'), ('grid', 1, grid), ('grid', 3, grid),
                                   ('unique', 1, unique), ('cycle', 31, None)):
        expected, first = counts(base, states, requests)
        actual, second = counts(fresh, states, requests)
        assert expected == actual
        print(name, states, first, second)
    print('ok')


if __name__ == '__main__':
    main(argv[1])
