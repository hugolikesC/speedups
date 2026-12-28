"""Differential and work-count checks for adjacent reply reuse."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        for key, value in changes:
            fields[key] = value
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, payload):
    size = min((len(items) for _, items in payload[1]), default=3)
    for k in sorted({0, min(1, size), min(4, size), size}):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert actual == expected, (k, actual, expected)


def identity(x):
    return x


def plain(x):
    return x * x - 7 * x


def bucket(x):
    return x % 11 - 5


INITIAL = (("flip", 0), ("left", 7), ("right", -1), ("extra", 9))
BIG = 1 << 320


def watched(x, read):
    if x == 0:
        return -3
    key = "right" if (x + read("flip")) % 2 else "left"
    part = read(key)
    return x * part + (read("extra") if part < 0 else read(key))


def boundaries():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), plain), (INITIAL, watched)):
        compare(score, identity, (initial, ()))
        compare(score, identity, (initial, (((), ()), ((), ()))))
        compare(score, identity, (initial, (((), (-BIG,)),)))
        compare(score, bucket, (initial, (((), (3, -3, -3, BIG, 0, 3)),)))
        compare(score, identity, (initial, (((), (4,) * 2048),)))
        compare(score, bucket, (initial, tuple(((), (0, i, -i, i)) for i in range(8))))

    base = tuple(range(-80, 80))
    for offset in (0, 1, 31, 32, 33, 64, 80, 128, 159, 160):
        inserted = base[:offset] + (-BIG, BIG, 1) + base[offset:]
        shortened = inserted[:offset] + inserted[offset + 33:]
        rows = (base, inserted, shortened, base, tuple(reversed(base)), base)
        for initial, score in (((), plain), (INITIAL, watched)):
            compare(score, identity, (initial, tuple(((), row) for row in rows)))


def invalidation():
    # Writes to an unused branch must survive until a later item needs it.
    even = (2,) * 128
    odd = even[:64] + (3,) + even[64:]
    steps = (
        ((), even),
        ((("right", -BIG), ("extra", 4)), even),
        ((("right", -6),), even),
        ((("extra", BIG),), odd),
        ((), even),
        ((("flip", 1),), even),
        ((("left", -2), ("extra", 13)), even),
        ((("flip", 0),), even),
        ((("left", -2),), even),
        ((("left", 19), ("right", -20)), (0,) * 128),
        ((("extra", -18),), (0,) * 128),
        ((("flip", 1),), odd),
    )
    compare(watched, identity, (INITIAL, steps))
    compare(watched, bucket, (INITIAL, steps))
    compare(watched, identity, (INITIAL, (((), even), ((("flip", 1),), ()),
                                         ((("right", 15),), ()), ((), even))))


def randomized():
    rng = Random(37251)
    pool = (-BIG, -99, -7, -1, 0, 1, 1, 2, 9, 10, BIG + 5)
    for initial, score in (((), plain), (INITIAL, watched)):
        for _ in range(100):
            frames = []
            row = ()
            for index in range(rng.randrange(1, 12)):
                changes = tuple((key, rng.choice(pool)) for key, _ in initial
                                if rng.randrange(4) == 0)
                action = rng.randrange(6)
                if index == 0 or action == 0:
                    size = rng.choice((0, 1, 2, 7, 32, 63, 64, 65, 99, 160))
                    row = tuple(rng.choice(pool) for _ in range(size))
                elif action == 1:
                    row = (rng.choice(pool),) * len(row)
                elif action == 2:
                    i = rng.randrange(len(row) + 1)
                    row = row[:i] + (rng.choice(pool),) + row[i + rng.randrange(3):]
                frames.append((changes, tuple(list(row))))
            compare(score, rng.choice((identity, bucket)), (initial, tuple(frames)))


def work_counts():
    # Instrument calls separately from the differential tests.
    calls = []

    def observe(x, read):
        calls.append(x)
        return watched(x, read)

    row = tuple(range(2, 258, 2))
    frames = (((), row), ((("right", -2),), tuple(list(row))),
              ((("left", 7),), row), ((), row[:64] + (3,) + row[64:]))
    payload = (INITIAL, frames)
    assert run(observe, identity, 0, payload) == reference(watched, identity, 0, payload)
    assert calls == list(row) + [3]
    assert sum(len(items) for _, items in frames) == 513

    calls.clear()
    dense = tuple(((("left", v),), row) for v in (2, 3, 5))
    payload = (INITIAL, dense)
    assert run(observe, identity, 3, payload) == reference(watched, identity, 3, payload)
    assert len(calls) == 3 * len(row)

    calls.clear()
    payload = (INITIAL, (((), (0,) * 80), ((("left", 20),), (0,) * 80)))
    assert run(observe, identity, 8, payload) == (tuple(range(8)),) * 2
    assert calls == [0]


if __name__ == "__main__":
    boundaries()
    invalidation()
    randomized()
    work_counts()
    print("OK - direct comparison, branch changes, block boundaries and work counts")
