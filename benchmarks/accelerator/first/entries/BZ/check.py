"""Position-by-position reference and bounded correctness cases."""

from random import Random

import candidate


BIG = 2 ** 335 + 61


def reference(score, post, k, payload):
    initial, frames = payload
    settings = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            settings[name] = value
        values = []
        for x in items:
            raw = score(x, settings.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        got = candidate.run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(v) is int for v in row)
                   for row in got)
        assert got == expected, (k, expected, got)


def same(x):
    return x


def watched(x, read):
    if x % 13 == 0:
        return x
    name = "a" if (x + read("gate")) % 2 else "b"
    base = read(name) + x
    if base < 0:
        return read("bias") - base * read(name)
    return base


def hand():
    prime = ((), (((), (4, 7, 4)),))
    assert candidate.run(same, same, 2, prime) == ((1, 0),)
    compare(same, same, ((), ()), (0, 1))
    compare(same, same, ((), (((), ()),)), (0,))
    compare(same, same, ((), (((), (-BIG,)),)), (0, 1))
    settings = (("gate", 1), ("a", -9), ("b", BIG), ("bias", 3))
    compare(watched, same, (settings, ()), (0, 1))
    compare(watched, same, (settings, (((("a", BIG),), (-1,)),)), (0, 1))
    compare(watched, same, (settings, (((("a", BIG),), (1, 2, 3, 1)),)), (0, 2))
    compare(watched, same, (settings, (((("a", BIG),), ()),)), (0,))
    same_key = (2,) * 60
    repeated = (((), same_key), ((("b", 10),), same_key),
                ((("gate", 0),), same_key), ((), same_key))
    compare(watched, same, (settings, repeated), (0, 1, 4, 60))
    keys = (-2, -3, 0, BIG, -BIG, 3, 7, 3) * 11
    frames = (((), keys), ((("b", BIG),), keys),
              ((("gate", 0),), ()), ((), keys), ((("a", 4),), keys),
              ((("gate", 1), ("b", -15)), keys[::-1]))
    compare(watched, same, (settings, frames), (0,))
    compare(watched, same, (settings, tuple(f for f in frames if f[1])),
            (1, 3, 15, len(keys)))


def patterns():
    first = tuple(range(-70, 74))
    reverse = first[::-1]
    mixed = reverse[:80] + (BIG, -BIG, BIG) + reverse[83:]
    repeated = tuple(range(40)) * 5
    jobs = (first, reverse, mixed, mixed, (-1,) * 16, mixed, repeated, repeated[::-1])
    payload = ((), tuple(((), job) for job in jobs))
    for score, post in ((same, same), (lambda x: x % 4, lambda v: -BIG * v),
                        (lambda x: x // 10, lambda v: v % 3),
                        (same, lambda x: int(x == 4)), (same, lambda x: -BIG)):
        compare(score, post, payload, (0, 1, 2, 5, 16))

    # Equal small raw scores recur after every setting replacement.
    keys = tuple(range(120))
    job = ((("offset", 0),), tuple(((("offset", i),), keys) for i in (1, 2, 2, -4)))
    compare(lambda x, read: (x + read("offset")) % 5, lambda raw: BIG - raw * raw,
            job, (0, 1, 3, 30))
    # Distinct integers can share a hash.
    colliding = tuple((2 ** 61 - 1) * i for i in range(-10, 10)) * 4
    compare(same, same, ((), (((), colliding),)), (0, 3, 80))
    # The prefix predicts many repeats, then the distinct tail fills both tables.
    long = (0,) * 36 + tuple(range(4200))
    payload = ((), (((), long), ((), long[:80])))
    compare(lambda x: x % 3 if x < 32 else x, lambda y: 3 - y,
            payload, (0, 7))


def randomized():
    for seed in (1, 2):
        rng = Random(seed)
        for active in (False, True):
            initial = (("gate", 0), ("a", 3), ("b", -6), ("bias", BIG)) if active else ()
            score = watched if active else lambda x: x * (x - 2) - 1
            for turn in range(4):
                frames = []
                previous = (1,) * 12
                for n in (15, 16, 23, 24, 31, 32, 33, 47, 48, 49, 72, 128, 159):
                    changes = tuple((field, rng.choice((0, 1, -3, BIG, -BIG)))
                                    for field, _ in initial if rng.randrange(4) == 0)
                    if rng.randrange(5) == 0:
                        xs = list(previous)
                    else:
                        pool = [BIG, -BIG, 0, 1, -1] + list(range(rng.choice((1, 6, 120))))
                        xs = [rng.choice(pool) for _ in range(n)]
                    if rng.randrange(2):
                        rng.shuffle(xs)
                    previous = tuple(xs)
                    frames.append((changes, previous))
                transform = same if turn % 2 else lambda v: v % 7 - 4
                compare(score, transform, (initial, tuple(frames)), (0, 1, 4, 11))


if __name__ == "__main__":
    hand()
    patterns()
    randomized()
    print("All checks passed")
