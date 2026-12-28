"""Independent position-by-position checks with an explicit tie breaker."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    results = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            results.append(tuple(order[:k]))
        else:
            results.append(tuple(values))
    return tuple(results)


def compare(score, post, k, payload, expected=None):
    want = reference(score, post, k, payload)
    if expected is not None:
        assert want == expected
    got = run(score, post, k, payload)
    assert type(got) is tuple
    for answer in got:
        assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert got == want, (k, got, want)


def identity(x):
    return x


def band(x):
    return x // 8


def watched(x, read):
    if x == 0:
        return -3
    if x < 0:
        return x + read("offset")
    if read("route") == 0:
        return x * read("left") + read("route")
    value = read("right")
    if value < 0:
        return value + read("offset")
    return x * value


def small():
    compare(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    fields = (("route", 0), ("left", 5), ("right", 5), ("offset", 1))
    for initial, score in (((), identity), (fields, watched)):
        for k in (0, 1):
            compare(score, band, k, (initial, ()), ())
            compare(score, band, k, (initial, (((), (-2,)),)))
        compare(score, identity, 0, (initial, (((), ()), ((), ()))), ((), ()))

    row = (1, 3, 0, -1) * 12
    frames = (
        ((), row),
        ((("route", 1),), row),        # new field read, same score
        ((("left", 100),), row),       # inactive arm
        ((("right", -9),), row),
        ((("offset", 80),), row),
        ((("offset", 80),), row),      # no-op
        ((), row[::-1]),
        (fields, row),
        ((("right", -4),), tuple(range(48))),
        ((("route", 1),), row),
    )
    for k in (0, 1, 2, 6, 7, len(row)):
        compare(watched, band, k, (fields, frames))
        compare(watched, identity, k, (fields, frames[:1]))
    compare(watched, identity, 0,
            (fields, (((), row), ((("left", -99),), ()), ((), row))))


def levels():
    big = 1 << 700
    rows = (
        (big,) * 96,
        (1, 2, 3, 4) * 24,
        (big, 33, 35, 32, 16, 17, -big, -1) + (0,) * 88,
        (100, 30, 27, 26, 10, 8) + (-1, -2, -3) * 30,
        (8, 7, 6, 5, 4, 3, 2, 1) + (0,) * 88,
        (1, -1, -2, 0, 5, big, -big, big + 1) * 12,
        tuple(range(96)),
        tuple(range(95, -1, -1)),
    )
    for post in (identity, band, lambda x: int(x % 3 == 0)):
        for k in (0, 1, 2, 3, 5, 12, 13, 96):
            compare(identity, post, k, ((), tuple(((), row) for row in rows)))


def randomized():
    fields = (("route", 0), ("left", 9), ("right", -9), ("offset", -2))
    pool = tuple(range(-7, 12)) + (-(1 << 510), 1 << 512)
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), lambda x: 1 - x * x), (fields, watched)):
            for k in (0, 1, 3, 9):
                for _ in range(10):
                    frames = []
                    for i in range(rng.randint(1, 9)):
                        changes = []
                        if initial:
                            count = rng.choice((0, 1, 1, 4))
                            for name, _ in rng.sample(initial, count):
                                value = rng.randrange(2) if name == "route" else rng.choice(pool)
                                changes.append((name, value))
                        if not i or rng.randrange(3):
                            n = rng.randint(k, 96)
                            keys = rng.sample(pool, rng.randint(1, len(pool)))
                            items = tuple(rng.choices(keys, k=n))
                        frames.append((tuple(changes), items))
                    compare(score, rng.choice((identity, band, abs)), k,
                            (initial, tuple(frames)))


if __name__ == "__main__":
    small()
    levels()
    randomized()
