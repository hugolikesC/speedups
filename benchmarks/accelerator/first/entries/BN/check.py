"""Independent per-position oracle and small reproducible stream checks."""

from random import Random

from candidate import run


BIG = 1 << 159


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for edits, items in frames:
        state.update(edits)
        if initial:
            values = [post(score(x, state.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(positions[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, k, payload, hand=None):
    expected = direct(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    answer = run(score, post, k, payload)
    assert answer == expected, (k, payload, answer, expected)
    assert type(answer) is tuple
    for row in answer:
        assert type(row) is tuple
        assert all(type(value) is int for value in row)


def same(x):
    return x


def points(raw):
    return raw // 4


def choose(x, read):
    if x < 0:
        return 1
    if x == 1:
        return read("fixed")
    field = "right" if read("gate") else "left"
    return (read(field) + read(field)) // 2


def hand_checks():
    initial = (("fixed", 12), ("left", 8), ("right", 8), ("gate", 0))
    for k in (0, 1):
        compare(choose, points, k, (initial, ()), ())
        compare(same, same, k, ((), ()), ())
        compare(same, same, k, ((), (((), (-BIG,)),)), ((0 if k else -BIG,),))
    compare(same, same, 0, ((), (((), ()),)), ((),))
    compare(same, same, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    compare(choose, points, 0, (initial, (((("fixed", -8),), (1,)),)), ((-2,),))

    # First switch leaves the visible score unchanged. A later edit to
    # the newly selected field must still reach every duplicate.
    items = (0, 1, 0, -1)
    frames = (
        ((), items),
        ((("gate", 1), ("left", 100)), items),
        ((("left", -BIG), ("right", 8)), items),
        ((("right", 12),), items),
        ((("right", -4),), items),
        ((("gate", 0), ("left", 40)), items),
    )
    compare(choose, points, 0, (initial, frames), (
        (2, 3, 2, 0), (2, 3, 2, 0), (2, 3, 2, 0),
        (3, 3, 3, 0), (-1, 3, -1, 0), (10, 3, 10, 0),
    ))
    compare(choose, points, 2, (initial, frames), (
        (1, 0), (1, 0), (1, 0), (0, 1), (1, 3), (0, 2),
    ))

    delayed = (
        ((("right", 71),), ()),
        ((("gate", 1),), (1,)),
        ((("right", -2),), ()),
        ((("right", -1),), (0, 0)),
        ((("right", BIG),), ()),
        ((), (0,)),
    )
    compare(choose, points, 0, (initial, delayed),
            ((), (3,), (), (-1, -1), (), (BIG // 4,)))

    repeats = (BIG, -BIG, -2, -1, BIG) * 4
    distinct = tuple(range(-9, 12))
    for row in (repeats, distinct):
        for k in (0, 1, 5, len(row)):
            compare(same, points, k, ((), (((), row),)))
            compare(choose, points, k, (initial, (((), row),)))


def conditional(x, read):
    if x % 7 == 0:
        return x
    branch = (read("0") + x) % 4
    field = str(branch + 1)
    value = read(field)
    if value < 0:
        return x + read("5") + read(field) + read("0")
    return x // 2 + read(field) + read(field) - value


def boundaries():
    # Cross both the frame bound and the edit budget. Delay the first
    # access to a changed name until a later window, then replace all fields.
    initial = tuple((str(i), 0) for i in range(12))
    frames = []
    for i in range(72):
        if i == 66:
            edits = tuple((name, BIG - j) for j, (name, _) in enumerate(initial))
        elif i < 33:
            edits = (("5", -i),)
        else:
            edits = tuple((str(j), j - i) for j in range(5))
        row = (0, 7, 14, 0) if i < 33 else (2, 4, -1, 2) * 4
        frames.append((edits, row))
    for k in (0, 1, 3):
        compare(conditional, points, k, (initial, tuple(frames)))
    wide = tuple((str(i), i) for i in range(140))
    stream = tuple((tuple((str(i), x - i) for i in range(66)), (x, 3, x))
                   for x in range(6))
    compare(conditional, points, 2, (wide, stream))


def random_checks():
    rng = Random(8473)
    numbers = (-BIG, BIG, -2, -1, 0, 1, 2, 4, 9)
    for watched in (False, True):
        for _ in range(65):
            initial = tuple((str(i), rng.choice(numbers)) for i in range(8)) if watched else ()
            state = dict(initial)
            frames = []
            k = rng.choice((0, 1, 3, 7))
            row = (BIG,) * k
            for _ in range(rng.randrange(1, 14)):
                edits = ()
                if watched:
                    names = rng.sample(tuple(state), rng.choice((0, 0, 1, 2, 4, 8)))
                    edits = tuple((name, rng.choice((state[name], rng.choice(numbers))))
                                  for name in names)
                    state.update(edits)
                mode = rng.randrange(5)
                if mode == 0:
                    row = row[::-1]
                elif mode == 1:
                    row += (rng.choice(numbers),)
                elif mode >= 3:
                    row = tuple(rng.choices(numbers, k=rng.randint(k, 24)))
                frames.append((edits, row))
            payload = initial, tuple(frames)
            score = conditional if watched else same
            compare(score, points, k, payload)
            compare(score, lambda x: (x % 5) * BIG, 0, payload)


if __name__ == "__main__":
    hand_checks()
    boundaries()
    random_checks()
