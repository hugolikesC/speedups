"""Differential checks against fresh evaluation at every position."""

from random import Random

import candidate


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(values)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(payload, score, post, limits):
    for k in limits:
        expected = reference(score, post, k, payload)
        actual = candidate.run(score, post, k, payload)
        assert type(actual) is tuple and len(actual) == len(expected)
        for frame, (found, wanted) in enumerate(zip(actual, expected)):
            assert type(found) is tuple and all(type(x) is int for x in found)
            assert found == wanted, (k, frame, found, wanted)


def identity(x):
    return x


def plain(*rows):
    return (), tuple(((), row) for row in rows)


def watched(x, read):
    if x < 0:
        return x
    field = "b" if (read("gate") + x) % 2 else "a"
    value = read(field)
    if value < 0:
        value += read("offset")
    return value * x + read(field)


def boundaries():
    assert candidate.run(identity, identity, 2, plain((4, 7, 4))) == ((1, 0),)
    compare(plain(), identity, abs, (0, 1))
    compare(plain((), (5,), (), ()), identity, abs, (0,))
    compare(plain((-2**401,), (2**401,), (0,)), abs, identity, (0, 1))
    fields = (("a", 4), ("b", 4), ("offset", -7), ("gate", 0))
    compare((fields, ()), watched, abs, (0,))
    frames = (((), ()), ((("a", -2),), ()), ((), (6,)), ((), ()))
    compare((fields, frames), watched, abs, (0,))
    row = tuple(range(-16, 144))
    changes = ((), (("gate", 1),), (("a", -2),), (("a", -2),),
               (("offset", 2**200), ("b", -7)), (("gate", 0),), ())
    data = (fields, tuple((edit, row) for edit in changes))
    compare(data, watched, abs, (0, 1, 8, 11, 160))
    grouped = tuple(range(-3, 9)) * 12
    data = (fields, tuple((edit, grouped) for edit in changes))
    compare(data, watched, lambda x: -x, (0, 1, 7, 144))


def stages():
    # Delayed indexing, all hits in a new order, partial overlap and a reset.
    a = tuple(range(192))
    b = a[12:] + a[:12]
    c = tuple(range(12, 204))
    shifted = tuple(x + 1024 for x in c)
    compare(plain(a, a, b, c, shifted, a[::-1], b), identity, abs, (0, 1, 9, 192))
    # Disjoint source ranges with overlapping score images.
    rows = tuple(tuple(range(s, s + 256)) for s in (0, 1024, 2050, 4090))
    compare(plain(*rows), lambda x: x % 1024, lambda y: 9 - y, (0, 4, 230))
    compare(plain(*rows), lambda x: x % 8, abs, (0, 1, 8, 16, 17))
    # Prefixes can misrepresent both the tail and the ordering of ties.
    bad = (2,) * 32 + tuple(range(32, 256))
    low = tuple(-100 if i % 4 == 0 else i % 5 for i in range(256))
    few = tuple(50 if i in (0, 6, 26) else -1 for i in range(256))
    huge = tuple((x % 13 - 6) * (2**61 - 1) for x in range(256))
    compare(plain(bad, low, few, (3,) * 256, huge), identity, identity,
            (0, 1, 2, 15, 16, 17, 256))
    # A second window can corroborate a weak signal or expose a cycle.
    dense = tuple(i % 31 for i in range(512))
    sparse = (1024,) + tuple(range(1024, 1535))
    compare(plain(dense, sparse, sparse[::-1]), abs, identity, (0, 2, 32))
    fresh = plain(tuple(range(512)), tuple(range(512, 1024)))
    compare(fresh, lambda x: x % 31, lambda x: x * x, (0, 2, 32))
    compare(fresh, lambda x: x % 64, lambda x: 9 - x, (0, 2, 32))
    # A familiar prefix can mask growing numbers of one-use keys.
    moving = tuple(tuple(range(32)) + tuple(range(x, x + 96))
                   for x in range(100, 900, 100))
    compare(plain(*moving, moving[0][:24]), abs, lambda y: -y, (0, 1, 8, 24))


def generated(seed):
    rng = Random(seed)
    initial = (("a", 3), ("b", -4), ("gate", 1), ("offset", 0))
    names = [key for key, _ in initial]
    domain = tuple(range(-9, 15)) + (-2**173, 2**94)
    sizes = (8, 15, 16, 17, 31, 32, 64, 127, 128, 240)
    for _ in range(5):
        frames = []
        for step in range(14):
            size = rng.choice(sizes)
            pool = domain if step % 3 else range(-1000, 1000)
            if frames and step % 4 == 1:
                row = frames[-1][1]
            else:
                row = tuple(rng.choice(pool) for _ in range(size))
            updates = tuple((name, rng.choice(domain))
                            for name in rng.sample(names, rng.randrange(5)))
            frames.append((updates, row))
        compare((initial, tuple(frames)), watched, lambda v: v % 9 - 4, (0, 1, 3, 8))
        compare(plain(*(row for _, row in frames)), lambda x: x * x, lambda y: -y,
                (0, 1, 3, 8))


if __name__ == "__main__":
    boundaries()
    stages()
    generated(1)
    generated(2)
