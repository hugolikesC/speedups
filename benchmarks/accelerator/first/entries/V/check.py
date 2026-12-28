"""Differential checks against independent full recomputation."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        for name, value in changes:
            fields[name] = value
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(positions[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, initial, frames):
    payload = initial, frames
    smallest = min((len(items) for _, items in frames), default=0)
    for k in sorted({0, 1, 3, 11, smallest}):
        if frames and k > smallest:
            continue
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for reply in actual:
            assert type(reply) is tuple
            assert all(type(x) is int for x in reply)
        assert actual == expected, (k, actual, expected)


def identity(x):
    return x


def plain(x):
    return x * (x + 3) - 8


def watched(x, read):
    if x % 7 == 0:
        return -x
    field = "red" if read("choice") % 2 else "blue"
    result = x + read(field) + read(field)
    if result < read("limit"):
        return result * read("scale")
    return result - read("limit")


def coarse(x):
    return abs(x) % 9 - 4


FIELDS = (("choice", 1), ("red", 4), ("blue", 4), ("limit", 10),
          ("scale", -2), ("other", 0))
BIG = 2 ** 321


def fixed():
    for fields, score in (((), plain), (FIELDS, watched)):
        compare(score, identity, fields, ())
        compare(score, identity, fields, (((), ()),))
        compare(score, identity, fields, (((), (-BIG,)),))
        compare(score, coarse, fields, (((), (1, 1, -1, 1, -1, BIG, -BIG)),))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    compare(identity, identity, (), (((), (BIG, -BIG, BIG, -1, BIG, -BIG)),))
    compare(watched, identity, FIELDS, (((("red", -97),), (1, 9)),))
    compare(watched, identity, FIELDS, (((), (2,) * 72), ((("red", 8),), (2,) * 73)))
    compare(coarse, plain, (), (((), tuple(range(0, 900, 9))),))
    compare(coarse, plain, (), (((), tuple(range(0, 900, 9)) + (1,)),))

    # The branch switches to an equal value before the new field changes.
    items = (1, 2, 7, 1, -3) * 55
    changes = ((), (("choice", 0),), (("blue", -BIG),), (("red", 3),),
               (("blue", -BIG), ("other", 1)), (("choice", 1), ("red", BIG)),
               FIELDS, (), (("scale", BIG),))
    compare(watched, identity, FIELDS, tuple((edits, items) for edits in changes))
    compare(watched, coarse, FIELDS, (((("blue", 42),), ()),
                                    ((("choice", 0),), (1,)), ((), ()), ((), (1,))))
    compare(watched, identity, FIELDS, tuple((edits, (7,) * 129) for edits in changes))

    # Partial blocks can change length or contain an edit after the first key.
    original = tuple(range(393))
    revised = original[:139] + (-BIG,) + original[140:]
    layouts = (original, revised, revised[:380], revised[:256], revised, revised,
               revised[::-1], original, original)
    compare(watched, identity, FIELDS, tuple(zip(changes, layouts)))
    compare(plain, coarse, (), tuple(((), x) for x in layouts))

    # Duplicate samples followed by fresh values exercise both cache limits.
    def mixed(x, read):
        return (x % 3 if x < 32 else x) + read("other")

    wide = tuple(range(800))
    compare(mixed, plain, FIELDS, (((), wide), ((("other", -5),), wide[::-1]),
                                   ((), (4,) * 32 + wide), ((), wide)))
    compare(identity, coarse, (), (((), (BIG,) * 2050 + (-BIG,)),))


def varied():
    for seed in (1, 2):
        rng = Random(seed)
        for case in range(32):
            fields, score = (FIELDS, watched) if case % 2 else ((), plain)
            size = rng.choice((1, 7, 24, 33, 127, 128, 129, 302))
            span = rng.choice((2, 26, 20000))
            items = tuple(rng.randint(-span, span) for _ in range(size))
            frames = []
            for _ in range(rng.randint(2, 10)):
                changes = tuple((name, rng.choice((old, -BIG, rng.randint(-8, 8))))
                                for name, old in fields if rng.randrange(4) == 0)
                mode = rng.randrange(5)
                if mode == 0:
                    items = tuple(rng.randint(-span, span) for _ in range(size))
                elif mode == 1 and items:
                    p = rng.randrange(len(items))
                    items = items[:p] + (rng.choice((BIG, -3, 0)),) + items[p + 1:]
                elif mode == 2:
                    items = items[::-1]
                frames.append((changes, items))
            compare(score, rng.choice((coarse, identity, plain)), fields, tuple(frames))


if __name__ == "__main__":
    fixed()
    varied()
    print("First-job differential checks passed")
