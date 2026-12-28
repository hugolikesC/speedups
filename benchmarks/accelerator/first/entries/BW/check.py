"""Compare every position with fresh evaluation and an explicit total order."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            final = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            final = tuple(post(score(x)) for x in items)
        if k:
            order = sorted(range(len(items)), key=lambda i: (-final[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(final)
    return tuple(answers)


def compare(score, post, k, payload):
    expected = reference(score, post, k, payload)
    got = run(score, post, k, payload)
    assert type(got) is tuple
    for answer in got:
        assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert got == expected, (k, got, expected)


def identity(x):
    return x


BIG = 2**190 + 13
FIELDS = (("route", 0), ("a", 9), ("b", 9), ("offset", -BIG),
          ("trim", 0), ("other", 1), ("extra", -4), ("zero", 0))


def branch(x, read):
    if x % 7 == 0:
        return x
    value = read("a" if read("route") == 0 else "b")
    if value < 0:
        return x // 4 + read("offset") + value
    if x % 3:
        return value * read("trim") + read("trim")
    return value + x % 5


def band(x):
    return -abs(x // 5)


def basic():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, fn in (((), identity), (FIELDS, branch)):
        edit = (("route", 1), ("b", -9)) if initial else ()
        for k in (0, 1):
            compare(fn, band, k, (initial, ()))
            compare(fn, band, k, (initial, ((edit, (-BIG,)),)))
        compare(fn, band, 0, (initial, (((), ()), (edit, ()), ((), (3,)), ((), ()))))


def runs():
    cuts = ((-8,) * 64, (4,) * 12 + (-7,) * 8 + (7,) * 24 + (4,) * 20,
            (6,) * 6 + tuple(range(-26, 26)) + (8,) * 6, tuple(range(64)),
            tuple(range(16)) * 4, tuple(range(64)), (BIG,) * 64)
    frames = tuple(((), xs) for xs in cuts)
    for k in (0, 1, 6, 27, 63, 64):
        compare(identity, abs, k, ((), frames))
        compare(lambda x: x // 8, band, k, ((), frames))
        compare(lambda x: x % 7, lambda x: -BIG, k, ((), frames))

    # Cold distinct scores, then isolated changes and a return to the old keys.
    row = tuple(range(80))
    revisions = (row, row[:5] + (BIG,) + row[6:], row, row[::-1], row)
    for k in (0, 17):
        compare(identity, band, k, ((), tuple(((), xs) for xs in revisions)))


def changing_reads():
    items = tuple(range(-12, 12)) * 2
    # The route changes with equal branch values before only b changes.
    edits = ((), (("other", 3),), (("route", 1),), (("b", -3),),
             (("offset", BIG),), (("a", 7),), (("b", -3),),
             (("b", 2), ("trim", -7)), (("route", 0),), (("b", 9),),
             (("trim", 2),), (("route", 1), ("offset", -17)))
    frames = tuple((delta, items) for delta in edits)
    frames += (((), items[::-1]), ((("trim", 0),), items), ((), (1,) * 48))
    for k in (0, 1, 10, 48):
        compare(branch, band, k, (FIELDS, frames))


def randomized(seed):
    rng = Random(seed)
    options = (-BIG, -7, -4, -1, 0, 1, 3, 9, BIG)
    names = tuple(name for name, _ in FIELDS)
    for initial, fn in (((), lambda x: (x * x - 21) // 3), (FIELDS, branch)):
        for k in (0, 1, 7):
            for job in range(5):
                items = tuple(rng.sample(range(-50, 50), 48))
                frames = []
                for step in range(15):
                    if step and rng.randrange(3) == 0:
                        length = rng.randrange(k, 81)
                        if rng.randrange(2):
                            items = tuple(rng.choice(options) for _ in range(length))
                        else:
                            items = tuple(rng.randrange(-120, 120) for _ in range(length))
                    edits = ()
                    if initial:
                        width = rng.choice((0, 1, 1, 2, len(names)))
                        edits = tuple((name, rng.choice(options))
                                      for name in rng.sample(names, width))
                    frames.append((edits, items))
                compare(fn, band, k, (initial, tuple(frames)))


if __name__ == "__main__":
    basic()
    runs()
    changing_reads()
    randomized(1)
    randomized(2)
