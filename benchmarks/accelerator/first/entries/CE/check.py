"""Independent positional evaluation and stable full sorting."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, payload, counts):
    for k in counts:
        expected = direct(score, post, k, payload)
        answer = run(score, post, k, payload)
        assert type(answer) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in answer)
        assert answer == expected, (k, answer, expected)


def identity(x):
    return x


def conditional(x, read):
    if x % 7 == 0:
        return -3
    field = "left" if (x + read("gate")) % 2 else "right"
    if read(field) > x:
        return read(field) + x * read("scale")
    return read(field) - read("gate")


def collisions(x):
    return (x % 5 - 2) ** 2


INITIAL = (("gate", 0), ("left", 8), ("right", 8), ("scale", -2))


def hand():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    check(identity, collisions, ((), ()), (0, 3))
    check(conditional, identity, (INITIAL, ()), (0,))
    check(identity, identity, ((), (((), ()), ((), (-9,)), ((), ()))), (0,))
    check(conditional, collisions, (INITIAL, (((), (0,)),)), (0, 1))
    items = (1, 2, -1, 0) * 40
    switch = (
        ((), items),
        ((("gate", 1),), items),
        ((("left", 30), ("scale", -2)), items),
        ((("right", -19),), items[::-1]),
        ((("right", -19),), items[::-1]),
        ((("scale", 1 << 301),), items),
    )
    check(conditional, identity, (INITIAL, switch), (0, 1, 4, 10, 160))
    check(conditional, collisions, (INITIAL, switch), (0, 2))
    check(conditional, identity, (INITIAL, (
        ((), items), ((("gate", 1), ("right", -9)), ()), ((), items),
    )), (0,))


def batches():
    # First-use collisions arise only after scoring. Several classes tie.
    cold = (), (((), tuple(range(256))),)
    check(lambda x: x % 8, collisions, cold, (0, 1, 4, 15))
    assert run(lambda x: x % 8, collisions, 4, cold) == ((0, 4, 5, 8),)
    big = 1 << 417
    cases = (
        (-big,) * 256,
        (big, -big) * 128,
        tuple(range(256)),
        tuple(range(256, 512)),
        tuple(range(400, 656)),
        tuple(range(655, 399, -1)),
        tuple(range(23)) * 12,
        tuple(range(10, 35)) * 10,
        (7,) * 64 + tuple(range(192)),
        tuple(range(64)) + (0,) * 192,
        (10,) * 80 + (11, 10, 11, 10) * 44,
        (10,) * 80 + (10, 9, 10, 9) * 44,
        (5, 6, 7, 8) * 64,
        (9, 6, 7, 8) * 64,
        (-2, -1, -2, -1) * 64,
        (-2, -1, -2, -1) * 64,
    )
    payload = (), tuple(((), items) for items in cases)
    check(identity, identity, payload, (0, 1, 2, 8, 16, 17, 250))
    check(lambda x: x % 8, collisions, payload, (0, 4, 15))
    check(lambda x: 101, identity, payload, (0, 5))
    # A misleading sample and a formerly unseen higher score at the very end.
    mixed = ((-2,) * 64 + tuple(range(511)) + (10 ** 90,))
    check(identity, identity, ((), (((), mixed),)), (0, 2, 6, 36))


def random_cases():
    rng = Random(328)
    for watched in (False, True):
        initial = INITIAL if watched else ()
        score = conditional if watched else lambda x: x * (x - 1) // 2
        for job in range(18):
            frames = []
            k = rng.choice((0, 1, 2, 3, 5, 13))
            old = None
            for _ in range(10):
                changes = tuple((name, rng.randrange(-9, 10))
                                for name, _ in initial if rng.randrange(4) == 0)
                width = rng.choice((1, 3, 11, 23, 80, 2000))
                n = rng.choice((k, k + 11, k + 12, 64, 107, 192))
                if old is not None and rng.randrange(4) == 0:
                    items = old
                else:
                    items = tuple(rng.randrange(width) - 7 for _ in range(n))
                frames.append((changes, items))
                old = items
            payload = initial, tuple(frames)
            check(score, collisions if job % 2 else identity, payload, (0, k))


if __name__ == "__main__":
    hand()
    batches()
    random_cases()
