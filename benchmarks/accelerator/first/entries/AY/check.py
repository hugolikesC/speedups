"""Small differential checks against full evaluation and a stable ordering."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(positions[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, k, payload):
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (k, payload, actual, expected)
    return actual


def identity(x):
    return x


def plain(x):
    return 3 * x - x % 4


def watched(x, read):
    if x == 0:
        return -3
    field = "left" if read("switch") % 2 == 0 else "right"
    offset = read(field)
    if offset < 0:
        offset += read("extra") - read(field)
    return x + offset + read(field)


def grade(y):
    return y // 7


def hand_cases():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert compare(identity, identity, 0, ((), ())) == ()
    assert compare(identity, identity, 0, ((), (((), ()),))) == ((),)
    assert compare(identity, identity, 1, ((), (((), (-3,)),))) == ((0,),)

    base = (("switch", 0), ("left", 2), ("right", -4), ("extra", 20))
    compare(watched, grade, 1, (base, ()))
    repeated = (1, 1, 1, 2, 1, 0, 2, 0)
    edits = (
        ((), repeated),
        ((("right", -6),), ()),
        ((("switch", 1),), repeated),
        ((("extra", 0),), repeated),
        ((("left", 3), ("switch", 0)), repeated),
        ((("switch", 0),), repeated),
    )
    results = compare(watched, identity, 0, (base, edits))
    assert tuple(row[:1] for row in results) == ((5,), (), (15,), (-5,), (7,), (7,))

    big = 1 << 300
    first = (8, 7, -3, 8, 7, 8, -3, 7, 8, 7, -3, 8)
    series = (first, first[::-1], (7,) * 4, (7, -3, -3), (-3, 7) * 5,
              (7, -big, big, 7) * 4, (big, -big) * 6, (-big,) * 8)
    payload = ((), tuple(((), items) for items in series))
    for k in (0, 1, 2, 3):
        compare(identity, grade, k, payload)
    assert compare(identity, grade, 3, payload)[0] == (0, 1, 3)
    for items in ((4, 7, 4, 18, 1, 2, 3, 5), tuple(range(25)), (3,) * 10):
        compare(plain, grade, len(items), ((), (((), items),)))
    # A prefix and midpoint of unique values can hide frequent keys.
    hidden = (100,) + (1, 2) * 8 + (99,) + (2, 1) * 8
    compare(plain, grade, 4, ((), (((), hidden),)))


def random_cases():
    choices = (-1, 0, 1, 8, 17, -(1 << 199), 1 << 167)
    fields = (("switch", 0), ("left", 4), ("right", -2), ("extra", 11))
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, ()), (watched, fields)):
            for k in (0, 1, 2, 5, 12):
                frames = []
                for i in range(36):
                    n = rng.randint(k, k + 50)
                    mode = i % 6
                    if mode == 0:
                        items = tuple(rng.choice(choices) for _ in range(n))
                    elif mode == 1:
                        items = items[::-1]
                    elif mode == 2:
                        items = frames[-1][1]
                    elif mode == 3:
                        items = (rng.choice(choices),) * n
                    elif mode == 4:
                        items = tuple(rng.sample(range(-100, 100), n))
                    else:
                        items = tuple(rng.randrange(-7, 8) for _ in range(n))
                    changes = ()
                    if initial and i % 4:
                        changes = tuple((name, rng.choice(choices)) for name, _ in initial
                                        if rng.randrange(3) == 0)
                    frames.append((changes, items))
                compare(score, grade, k, (initial, tuple(frames)))


if __name__ == "__main__":
    hand_cases()
    random_cases()
