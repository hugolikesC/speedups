"""Compare every reply with an uncached full sort."""

from itertools import product
from random import Random

import candidate


BIG = (1 << 240) + 13
FIELDS = (("mode", 0), ("a", 1), ("b", 1), ("scale", -3), ("bias", 4))


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload):
    before = repr(payload)
    expected = direct(score, post, k, payload)
    actual = candidate.run(score, post, k, payload)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and all(type(x) is int for x in row)
    assert actual == expected, (k, actual, expected)
    assert repr(payload) == before
    return actual


def identity(x):
    return x


def conditional(x, read):
    if x % 5 == 0:
        return x
    name = "a" if (x + read("mode")) % 2 else "b"
    value = read(name)
    if value < 0:
        return x * read("scale") - read(name)
    return x // 2 + value + read("bias")


def transform(x):
    return BIG * (x % 7 - 3) if x % 4 else -x


def examples():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), identity), (FIELDS, conditional)):
        assert compare(score, transform, 0, (initial, ())) == ()
        assert compare(score, transform, 0, (initial, (((), ()),))) == ((),)
        for k in (0, 1):
            compare(score, transform, k, (initial, (((), (-BIG,)),)))
        for k in (0, 1, 5):
            compare(score, transform, k, (initial, (((), (-1,) * 5),)))
    compare(conditional, transform, 0, (FIELDS, (
        ((), (1, 2, 1)), ((("mode", 1), ("b", -BIG)), ()), ((), (1, 2, 1))
    )))

    def choose(x, read):
        return x if x else read("b" if read("mode") else "a")

    # A branch changes at equal value, then approaches and crosses the cutoff.
    items = (0, 7, 4, 0, 2)
    edits = ((), (("mode", 1),), (("b", 3),), (("b", 4),),
             (("a", 99),), (("b", 9),), (("b", -9),))
    frames = tuple((edit, items) for edit in edits)
    assert compare(choose, identity, 2, (FIELDS, frames)) == (
        (1, 2), (1, 2), (1, 2), (1, 0), (1, 0), (0, 3), (1, 2))
    compare(choose, identity, 0, (FIELDS, frames))
    compare(choose, transform, 1, (FIELDS, (((("mode", 1), ("b", BIG)), items),)))


def rank_cases():
    repeated = tuple(range(8)) * 256
    assert compare(lambda x: x // 2, identity, 4, ((), (((), repeated),))) == (
        (6, 7, 14, 15),)
    sparse = (0,) * 64 + (3, -1, 3, 3) + (0,) * 60
    assert compare(identity, identity, 4, ((), (((), sparse),))) == ((64, 66, 67, 0),)
    for items in (sparse, (3, 8, 8, 3) * 64, tuple(range(140)),
                  tuple(range(63, -1, -1)), (BIG, 2, -BIG) * 17,
                  tuple(range(16)) + (1,) * 100 + tuple(range(16, 32))):
        for k in (0, 1, 2, 5, len(items) // 8, len(items)):
            compare(identity, identity, k, ((), (((), items),)))
            compare(lambda x: x % 3, transform, k, ((), (((), items),)))
    # Prefix winners tied with the suffix, strict improvements and dense tails.
    for pattern in product((-2, 0, 2), repeat=4):
        row = (0, 1, 0, 1, 0, 1) + pattern * 10 + (0, 1)
        compare(identity, identity, 4, ((), (((), row),)))


def randomized(seed):
    rng = Random(seed)
    pool = (-BIG, BIG, -11, -5, -2, -1, 0, 1, 2, 3, 7, 12)
    for initial, score in (((), identity), (FIELDS, conditional)):
        for trial in range(36):
            k = rng.choice((0, 0, 1, 2, 4, 9))
            frames = []
            for j in range(1 if trial % 3 == 0 else 7):
                n = rng.randint(k, 155)
                if j in (1, 2, 6):
                    items = frames[-1][1]
                elif j == 4:
                    items = frames[-1][1][::-1]
                elif j == 3:
                    items = tuple(rng.sample(range(-300, 300), n))
                else:
                    items = tuple(rng.choices(pool, k=n))
                changes = ()
                if initial and j != 1:
                    count = len(initial) if j == 5 else rng.randrange(3)
                    changes = tuple((name, rng.choice(pool))
                                    for name, _ in rng.sample(initial, count))
                frames.append((changes, items))
            compare(score, transform, k, (initial, tuple(frames)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    examples()
    rank_cases()
    for seed in (1, 2):
        randomized(seed)
    print("First-job checks passed")
