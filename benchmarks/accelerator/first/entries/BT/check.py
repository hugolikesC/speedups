"""Differential checks against per-position evaluation and explicit tie order."""

from itertools import product
from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    out = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            out.append(tuple(order[:k]))
        else:
            out.append(tuple(values))
    return tuple(out)


def compare(score, post, payload, ks):
    saved = []
    for k in ks:
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for row in actual:
            assert type(row) is tuple and all(type(x) is int for x in row)
        assert actual == expected, (k, payload, expected, actual)
        saved.append((actual, expected))
    assert all(old == expected for old, expected in saved)


def identity(x):
    return x


def conditional(x, read):
    if x % 7 == 0:
        return x
    mode = read("mode")
    if (mode + x) % 2:
        return read("left") * (x + 1) + read("mode")
    if read("right") > 0:
        return read("right") - read("extra") * x
    return -x


def band(x):
    return (x // 3) % 9 - 5


def basics():
    huge = 1 << 300
    setup = (("mode", 0), ("left", -huge), ("right", 4), ("extra", 5))
    compare(identity, identity, ((), ()), (0, 1))
    compare(conditional, band, (setup, ()), (0, 3))
    compare(identity, identity, ((), (((), ()), ((), (4,)), ((), ()))), (0,))
    compare(conditional, band, (setup, (((("mode", 1),), (2,)),)), (0, 1))
    sample = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, sample) == ((1, 0),)

    values = (-huge, -1, huge, huge - 1, 1) * 24
    moved = (huge, 99) + values[::-1] + (-huge,)
    fresh = tuple(range(200, 300))
    orders = (values, values, moved, fresh, fresh[::-1], fresh[1:] + (500,), values)
    frames = tuple(((), items) for items in orders)
    compare(identity, identity, ((), frames), (0, 1, 2, 8, 9, 100))
    compare(identity, lambda x: -huge, ((), frames), (1, 2, 100))
    compare(conditional, band, (setup, frames), (0, 1, 3, 100))
    dense = tuple((tuple((name, value + i // 2) for name, value in setup), items)
                  for i, items in enumerate(orders))
    compare(conditional, identity, (setup, dense), (0, 1, 3, 100))

    first = (1, -1, 2, -2, 0, 7, huge, 2)
    short = (7, 0)
    frames = (
        ((("left", 12),), first),
        ((("right", 0),), first),
        ((("extra", -huge),), first),
        ((("mode", 1), ("right", 2)), first),
        ((("mode", 1),), short),
        ((("extra", huge),), short),
        ((("left", -18),), first),
        ((("mode", 0),), first),
        ((), first[::-1]),
    )
    compare(conditional, band, (setup, frames), (0, 1, 2))
    compare(conditional, identity, (setup, frames + (((), ()),)), (0,))


def boundary():
    names = ("front", "winner", "later", "last")
    items = (0, 1, 2, 2, 3, 0)
    initial = tuple(zip(names, (8, 9, 8, 7)))

    def score(x, read):
        return read(names[x])

    # Allow ties on either side of the boundary and later expose skipped losers.
    for values in product((7, 8, 9), repeat=4):
        frames = [((), items)]
        for i, value in zip((3, 2, 0, 1), values):
            frames.append((((names[i], value),), items))
        frames.append(((("winner", -1),), items[::-1]))
        compare(score, identity, (initial, tuple(frames)), (0, 1, 2, 3, 6))


def steady():
    plain = tuple(((), tuple(range(64))) for _ in range(24))
    compare(identity, identity, ((), plain), (0, 1, 4, 64))

    names = tuple("priority" + str(i) for i in range(32))
    fields = tuple(zip(names, range(32)))
    frames = [((), tuple(range(32)))]
    for i in range(10):
        frames.append((((names[i], -1),), tuple(range(32))))

    def score(x, read):
        return read(names[x])

    compare(score, identity, (fields, tuple(frames)), (0, 1, 2, 32))


def mixed():
    names = ("mode", "left", "right", "extra", "spare")
    for seed in (1, 2):
        rng = Random(seed)
        for width in (0, 1, 2, 5):
            for _ in range(12):
                initial = tuple((name, rng.randrange(-5, 6)) for name in names) if width else ()
                frames = []
                items = ()
                for i in range(rng.randrange(1, 25)):
                    edits = tuple((name, rng.randrange(-5, 6))
                                  for name in rng.sample(names, width))
                    if not i or rng.randrange(4) == 0:
                        items = tuple(rng.randrange(-12, 13) for _ in range(rng.randrange(2, 60)))
                    elif rng.randrange(8) == 0:
                        items = items[::-1]
                    frames.append((edits, items))
                limit = min(len(row) for _, row in frames)
                score = conditional if initial else abs
                compare(score, band, (initial, tuple(frames)), (0, 1, 2, limit))


if __name__ == "__main__":
    basics()
    boundary()
    steady()
    mixed()
    print("Differential checks passed")
