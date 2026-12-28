"""Independent fresh evaluation of every requested position."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for field, value in changes:
            fields[field] = value
        row = []
        for x in items:
            value = score(x, fields.__getitem__) if initial else score(x)
            row.append(post(value))
        if k:
            positions = sorted(range(len(row)), key=lambda i: (-row[i], i))
            row = positions[:k]
        replies.append(tuple(row))
    return tuple(replies)


def compare(score, post, k, payload):
    expected = direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (k, actual, expected)
    return actual


def identity(x):
    return x


def grade(x):
    return 3 - abs(x % 11 - 5)


def conditional(x, read):
    if x % 7 == 0:
        return x // 7
    name = "left" if (x + read("switch")) % 2 else "right"
    value = read(name)
    if value < 0:
        return x + read("shift") + read(name)
    return (x - value) % 5


def examples():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert compare(identity, grade, 0, ((), ())) == ()
    assert compare(identity, grade, 0, ((), (((), ()),))) == ((),)
    assert compare(identity, grade, 1, ((), (((), (-5,)),))) == ((0,),)
    assert compare(identity, grade, 0, ((), (((), (-5,)),))) == ((2,),)

    huge = 2**245 + 17
    row = (-huge, 0, huge, huge, 1, -huge)
    plain = ((), (((), row), ((), row), ((), row[::-1])))
    for k in (0, 1, 4, 6):
        compare(identity, lambda x: -x * x, k, plain)

    initial = (("left", 3), ("right", 3), ("switch", 0), ("shift", 9))
    same = (1, 2, 1, -7, 4) * 14
    changes = ((), (("switch", 1),), (("right", -3),),
               (("shift", -huge), ("left", 9)), (("switch", 0),), ())
    for k in (0, 1, 5):
        compare(conditional, grade, k, (initial, tuple((c, same) for c in changes)))
    compare(conditional, identity, 0, (initial, (((), ()), ((("shift", 1),), ()),
                                                 ((("right", -1),), (2,)))))

    # Disjoint keys, mostly shared intermediate scores, then large tie groups.
    first = tuple(range(64))
    second = tuple(range(128, 191)) + (255,)
    rows = (first, second, second[::-1], tuple(range(256, 320)),
            tuple(i * 128 for i in range(100)), (2,) * 100)
    job = ((), tuple(((), xs) for xs in rows))
    for k in (0, 1, 4, 64):
        compare(lambda x: x % 128, grade, k, job)
    ties = ((), (((), tuple(range(96))),))
    assert compare(lambda x: x % 4, lambda y: y % 2, 4, ties) == ((1, 3, 5, 7),)

    # Distinct tails push a shared table past its storage limit.
    rows = tuple(((), (0,) * 128 + tuple(range(i, i + 1408)))
                 for i in (1, 1409, 2817))
    compare(identity, grade, 0, ((), rows))


def random_cases():
    rng = Random(2)
    fields = (("left", -7), ("right", 8), ("switch", 1), ("shift", 0))
    pool = tuple(range(-20, 31)) + (-(2**171), 2**133 + 21)
    for initial, score in (((), identity), (fields, conditional)):
        for k in (0, 1, 3, 15):
            for _ in range(10):
                frames = []
                for i in range(7):
                    changes = tuple((name, rng.choice(pool)) for name, _ in initial
                                    if rng.randrange(3) == 0)
                    if i and rng.randrange(3) == 0:
                        items = frames[-1][1]
                    else:
                        length = rng.choice((k, k + 1, 31, 32, 48, 97))
                        items = tuple(rng.choice(pool) for _ in range(length))
                    frames.append((changes, items))
                compare(score, grade, k, (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    random_cases()
