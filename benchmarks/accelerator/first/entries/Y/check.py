"""Independent position-by-position differential checks."""

from random import Random

from candidate import run


BIG = (1 << 257) + 37


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = tuple(post(score(item, fields.__getitem__)) for item in items)
        else:
            values = tuple(post(score(item)) for item in items)
        if k:
            order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
            replies.append(tuple(order[:k]))
        else:
            replies.append(values)
    return tuple(replies)


def check(score, post, k, payload, manual=None):
    want = direct(score, post, k, payload)
    if manual is not None:
        assert want == manual
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    for frame in actual:
        assert type(frame) is tuple and all(type(x) is int for x in frame)
    assert actual == want, (payload, k, actual, want)


def same(x):
    return x


def switch(item, read):
    if item < 0:
        return item
    name = "right" if read("gate") else "left"
    return read(name) + read("gate") - read("gate")


def hand():
    check(same, same, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    check(same, same, 0, ((), ()), ())
    check(same, same, 1, ((), ()), ())
    check(same, same, 0, ((), (((), ()), ((), (-BIG,)))), ((), (-BIG,)))
    check(same, same, 1, ((), (((), (BIG,)),)), ((0,),))

    fields = (("gate", 1), ("left", -1), ("right", 7))
    items = (1, 1, -2)
    # The first two reads use overrides. The next branch needs an untouched
    # initial field, and changes its dependency without changing its value.
    frames = (
        ((("gate", 0), ("left", 7)), items),
        ((("gate", 1),), items),
        ((("left", 88),), items),
        ((("right", -10),), items),
        ((("right", 4), ("gate", 0), ("left", -2)), items),
        ((), (-2, 1, 1)),
    )
    check(switch, same, 0, (fields, frames),
          ((7, 7, -2),) * 3 + ((-10, -10, -2), (-2, -2, -2), (-2, -2, -2)))
    check(switch, same, 2, (fields, frames),
          ((0, 1),) * 3 + ((2, 0), (0, 1), (0, 1)))
    check(switch, same, 0, (fields, ()), ())
    check(switch, same, 1, (fields, (((), (1,)),)), ((0,),))
    # Reading gate loads the base fields. The earlier override must survive.
    check(switch, same, 0, (fields, (((("right", -17),), (1, 1)),)), ((-17, -17),))
    check(switch, same, 0, (fields, (((), items), ((("right", BIG),), ()),
                                    ((), items))), ((7, 7, -2), (), (BIG, BIG, -2)))
    # One very common maximum and one rare maximum exercise both rank paths.
    ties = (0, 2, 2, -1) * 8
    check(same, same, 4, ((), (((), ties),)), ((1, 2, 5, 6),))
    check(same, same, 4, ((), (((), (BIG,) + ties),)), ((0, 2, 3, 6),))


def routed(key, read):
    if key % 5 == 0:
        return key
    route = (read("route") + key) % 3
    name = ("a", "b", "c")[route]
    value = read(name)
    if value < 0:
        return read("bias") + read(name) - key
    return value + key * read("route")


def random_checks():
    fields = (("route", 0), ("a", BIG), ("b", -20), ("c", 1), ("bias", 6))
    pool = (-BIG, -19, -7, -2, -1, 0, 1, 2, 5, 9, 17, BIG)
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), lambda x: x * (x - 4)), (fields, routed)):
            for k in (0, 1, 2, 6):
                for length in (1, 2, 7, 19):
                    for variety in (1, 4, len(pool)):
                        current = dict(initial)
                        frames = []
                        for i in range(length):
                            if not i or rng.randrange(3):
                                n = rng.randint(k, 57)
                                items = tuple(rng.choices(pool[:variety], k=n))
                            changes = ()
                            if initial and rng.randrange(4):
                                names = rng.sample(tuple(current), rng.randint(1, len(current)))
                                changes = tuple((name, rng.choice(pool) if rng.randrange(3)
                                                 else current[name]) for name in names)
                                current.update(changes)
                            frames.append((changes, items))
                        payload = initial, tuple(frames)
                        check(score, same, k, payload)
                        check(score, lambda x: x // 23, k, payload)


if __name__ == "__main__":
    hand()
    random_checks()
