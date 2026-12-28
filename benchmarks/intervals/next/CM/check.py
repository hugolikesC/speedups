"""Differential checks. Pass the reviewed interval.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ('payload',)

    def __init__(self, value):
        object.__setattr__(self, 'payload', value)

    def forbidden(self, *args):
        raise AssertionError('An opaque value was inspected')

    __setattr__ = __delattr__ = __bool__ = __repr__ = __hash__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = forbidden


def step(item, position, state):
    mapping, weight = item.payload
    end = (mapping[state] + position) % len(mapping)
    sign = -1 if (state + position + weight) % 3 else 1
    return end, sign, (state + 1) * weight + 17 * position


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    a, b = 1, 0
    for pos, item in enumerate(piece, offset):
        state, c, d = step(item, pos, state)
        a, b = c * a, c * b + d
    return state, Opaque((a, b))


def join(left, right):
    # Apply the right affine map after the left. Order matters.
    a, b = left.payload
    c, d = right.payload
    return Opaque((c * a, c * b + d))


def slow(items, indices, state):
    # Evaluate at two points, independently of the summary composition.
    x, y = 0, 1
    for i in indices:
        state, a, b = step(items[i], i, state)
        x, y = a * x + b, a * y + b
    return state, (y - x, x)


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2
    state, obj = pair
    assert type(state) is int and type(obj) is Opaque
    assert type(obj.payload) is tuple and all(type(x) is int for x in obj.payload)
    return state, obj.payload


def differential(base, seed, states, width):
    rng = Random(seed)

    def item():
        return Opaque((tuple(rng.randrange(states) for _ in range(states)),
                       rng.randrange(-1000, 1001)))

    identity = Opaque((1, 0))
    items = [item() for _ in range(23)]
    if states == 11:
        # A tail, a second tail joining a rotated cycle, and disjoint cycles.
        items[0] = Opaque(((1, 2, 3, 4, 2, 4, 5, 8, 7, 9, 9), -7))
    original = tuple(items)
    ref = base(original, scan, join, identity, states=states, width=width)
    view = make(base, original, scan, join, identity, states=states, width=width)
    other = make(base, original, scan, join, identity, states=states, width=width)
    saved = []

    def check(actual, known, plain=None):
        value = unpack(known)
        assert unpack(actual) == value
        if plain is not None:
            assert value == plain
        saved.append((actual, value))

    counts = (0, 1, 2, 3, 6, 17, 65, 257, 10**12 + 3, (1 << 63) - 1)
    for s in range(states):
        for count in reversed(counts):
            plain = slow(items, [0] * count, s) if count < 300 else None
            check(view.repeat(0, count, s), ref.repeat(0, count, s), plain)

    for _ in range(90):
        pos, s = rng.randrange(len(items)), rng.randrange(states)
        op = rng.randrange(8)
        if op < 3:
            lo, hi = sorted((rng.randrange(24), rng.randrange(24)))
            check(view.query(lo, hi, s), ref.query(lo, hi, s),
                  slow(items, range(lo, hi), s))
        elif op < 6:
            count = rng.choice(counts)
            plain = slow(items, [pos] * count, s) if count < 300 else None
            check(view.repeat(pos, count, s), ref.repeat(pos, count, s), plain)
        elif op == 6:
            edits = ((pos, item()), (0, item()), (pos, item()), (22, items[22]))
            assert view.replace(edits) is ref.replace(edits) is None
            for i, value in edits:
                items[i] = value
            check(view.repeat(pos, 23, s), ref.repeat(pos, 23, s),
                  slow(items, [pos] * 23, s))
            check(view.query(0, 23, s), ref.query(0, 23, s),
                  slow(items, range(23), s))
        else:
            assert view.clear() is ref.clear() is None
        assert unpack(other.repeat(0, 9, s)) == slow(original, [0] * 9, s)
    del view, ref, other
    assert all(unpack(reply) == value for reply, value in saved)


def sliding(base):
    # Exercise both sides of a temporary origin before closing the cycle.
    items = (Opaque((tuple((s + 1) % 41 for s in range(41)), -3)),)
    identity = Opaque((1, 0))
    ref = base(items, scan, join, identity, states=41)
    view = make(base, items, scan, join, identity, states=41)
    for order in (range(41), range(40, -1, -1)):
        view.clear()
        ref.clear()
        for n in (17, 12, 31, 41, 42, 3, 127):
            for s in order:
                wanted = slow(items, [0] * n, s)
                assert unpack(view.repeat(0, n, s)) == unpack(ref.repeat(0, n, s)) == wanted


def measured(factory, requests):
    calls = [0, 0]

    def advance(piece, offset, s):
        calls[0] += 1
        total = 0
        for change in piece:
            total += s + 1
            s = (s + change) % 127
        return s, total

    def add(x, y):
        calls[1] += 1
        return x + y

    view = factory((1,), advance, add, 0, states=127)
    for state, count in requests:
        result = view.repeat(0, count, state)
        whole, rest = divmod(count, 127)
        expected = whole * (127 * 128 // 2)
        expected += sum((state + i) % 127 + 1 for i in range(rest))
        assert result == ((state + count) % 127, expected)
        assert type(result) is tuple and all(type(x) is int for x in result)
    return tuple(calls)


def main(path):
    spec = spec_from_file_location('interval', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    sliding(base)
    for seed in (1, 2):
        for states, width in ((1, 1), (2, 128), (11, 3)):
            differential(base, seed, states, width)
    empty = make(base, (), scan, join, None)
    assert empty.query(0, 0) == (0, None) and empty.replace(()) is None
    null = make(base, (None,), lambda x, p, q: (q, None), lambda a, b: None, None)
    assert null.repeat(0, 10**15) == (0, None)
    assert null.repeat(0, 0) == (0, None)

    def fresh(*args, **kwargs):
        return make(base, *args, **kwargs)

    print('case requests base_scans base_joins candidate_scans candidate_joins')
    for name, requests in (
        ('cold', ((0, 2**63 - 1),)),
        ('rotations', tuple((s, 2**63 - 1) for s in range(127))),
        ('variable', tuple((s, 10**14 + s * 271) for s in range(127))),
        ('forward', tuple((s, 67) for s in range(127))),
        ('reverse', tuple((s, 67) for s in reversed(range(127)))),
        ('scattered', tuple((s * 61 % 127, 67) for s in range(127))),
    ):
        print(name, len(requests), *measured(base, requests),
              *measured(fresh, requests))
    print('All checks passed.')


if __name__ == '__main__':
    main(argv[1])
