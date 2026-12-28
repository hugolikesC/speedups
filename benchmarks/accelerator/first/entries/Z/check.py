"""Differential checks for ordered replies under both callback signatures."""

from random import Random

from candidate import run


BIG = 10**80
INITIAL = (("gate", 0), ("left", 10), ("right", 12), ("extra", 17))


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for updates, keys in frames:
        state.update(updates)
        if initial:
            row = [post(score(x, state.__getitem__)) for x in keys]
        else:
            row = [post(score(x)) for x in keys]
        if k:
            order = sorted(range(len(row)), key=lambda i: (-row[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(row))
    return tuple(replies)


def check(score, post, k, payload):
    expected = direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row)
               for row in actual)
    assert actual == expected, (k, payload, expected, actual)
    return actual


def identity(x):
    return x


def watched(x, read):
    if x < 0:
        return -x
    if not x:
        return read("right") if read("gate") else read("left")
    return read("extra") + read("extra") - x


def bucket(value):
    return value // 10


def examples():
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    rows = (9, 3, 9, 5) * 16
    assert check(identity, identity, 0, ((), (((), rows),) * 8)) == (rows,) * 8
    tied = (29, 23, 10, 29) * 12
    assert check(identity, bucket, 3, ((), (((), tied),))) == ((0, 1, 3),)
    for initial, score in (((), identity), (INITIAL, watched)):
        for k in (0, 1):
            check(score, identity, k, (initial, ()))
            check(score, identity, k, (initial, (((), (-BIG,)),)))
        check(score, identity, 0, (initial, (((), ()),)))
        for items in ((-BIG,) * 36, tuple(range(48)), (0, 7, 7, 3, 4, 7) * 10,
                      (BIG, 1, -1, BIG + 1) * 8, (-1, 0, 2, 1) * 512,
                      (7,) + tuple(range(8)) * 4, (1, 2, 1) * 9 + (BIG,)):
            for k in (0, 1, 3, len(items)):
                check(score, identity, k, (initial, (((), items),)))
        repeated = tuple(((("gate", 1),) if initial else (), tuple([2, 0, 0, -2]))
                         for _ in range(4))
        check(score, identity, 0, (initial, repeated))
        check(score, bucket, 2, (initial, repeated))


def switches():
    # A new branch gives the same bucket and acquires a new dependency.
    row = (0, -19, 0, 1)
    frames = (((), row), ((("gate", 1),), row), ((("right", 31),), row),
              ((("left", 40),), row), ((("right", -20),), (1, -19, 1)),
              ((), row), ((("gate", 0),), row), ((("gate", 0),), row))
    assert check(watched, bucket, 0, (INITIAL, frames)) == (
        (1, 1, 1, 3), (1, 1, 1, 3), (3, 1, 3, 3), (3, 1, 3, 3),
        (3, 1, 3), (-2, 1, -2, 3), (4, 1, 4, 3), (4, 1, 4, 3))
    check(watched, bucket, 3, (INITIAL, frames))
    check(watched, identity, 0, (INITIAL, (((("gate", 1),), ()), ((), row))))
    full = (("gate", 1), ("right", BIG), ("extra", -BIG), ("left", 17))
    overwrite = (((), row), (full, row), (full[::-1], row), ((), row[::-1]),
                 (INITIAL, row[::-1]), (INITIAL, row), (full, row))
    for k in (0, 1, 2, 4):
        check(watched, identity, k, (INITIAL, overwrite))


def random_cases():
    rng = Random(247)
    pool = (-BIG, -21, -1, 0, 1, 2, 7, 11, BIG + 1)
    for _ in range(120):
        initial, score = rng.choice(((INITIAL, watched), ((), identity)))
        post = rng.choice((identity, bucket))
        k = rng.choice((0, 0, 1, 2, 4, 7))
        frames = []
        for _ in range(rng.randrange(1, 12)):
            if frames and rng.randrange(2):
                items = tuple(list(frames[-1][1]))
                if rng.randrange(4) == 0:
                    items = items[::-1]
            else:
                size = rng.randrange(k, 65)
                items = tuple(rng.choice(pool) for _ in range(size))
            if initial and frames and rng.randrange(5) == 0:
                changes = frames[-1][0]
            else:
                changed = rng.sample(initial, rng.randrange(len(initial) + 1))
                changes = tuple((name, rng.choice(pool)) for name, _ in changed)
            frames.append((changes, items))
        check(score, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    switches()
    random_cases()
