"""Differential checks against fresh evaluation and an explicit position tie key."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for edits, items in frames:
        state.update(edits)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            ordered = sorted((-value, i) for i, value in enumerate(values))
            replies.append(tuple(i for _, i in ordered[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload, sizes):
    for k in sizes:
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert expected == actual, (k, payload, expected, actual)


def identity(x):
    return x


def watched(x, read):
    if not x:
        return -7
    gate = read("gate")
    name = "left" if (gate + x) % 2 else "right"
    adjustment = read(name) + read(name)
    if adjustment < 0:
        return adjustment - read("extra")
    return x * adjustment + read("gate")


def rounded(x):
    return x // 13 % 7 - 4


def main():
    fields = (("gate", 0), ("left", 3), ("right", -2), ("extra", 6), ("other", 9))
    huge = 1 << 300
    items = (1, -1, -2, huge, -huge, 0, 2, 1, -2, 2, 0, 2**61 - 1)
    for initial, score in (((), identity), (fields, watched)):
        compare(score, identity, (initial, ()), (0, 1))
        compare(score, identity, (initial, (((), ()),)), (0,))
        first = (("gate", -3),) if initial else ()
        for size in (1, 4, len(items)):
            part = items[:size]
            compare(score, identity, (initial, ((first, part),)), range(size + 1))
            compare(score, rounded, (initial, ((first, part), ((), part))), range(size + 1))

    edits = ((("gate", 2),), (("extra", -huge),), (("gate", 3),),
             (("left", -4), ("right", 17)), (("other", -9),),
             (("left", -4),), (("extra", 10),), (("gate", 2),), ())
    compare(watched, identity, (fields, tuple((c, items) for c in edits)), range(13))
    moving = (items, (), (huge,), (0,), items[::-1], items, (), (), items)
    compare(watched, rounded, (fields, tuple(zip(edits, moving))), (0,))
    dense = tuple(((("factor", v),), items) for v in (3, 0, -huge, 2, 2))
    compare(lambda x, read: x * read("factor"), identity,
            ((("factor", 1),), dense), (0, 1, 5, len(items)))

    # Exact plateau, a maximum occurring just too rarely, and different inputs
    # that yield the same score vector.
    plateaus = ((-huge,) * 96, (2,) * 96, (1, 4, 3) * 32,
                (0,) * 85 + (huge,) * 11, tuple(range(96)), (1, 4, 3) * 32)
    frames = tuple(((), batch) for batch in plateaus)
    compare(identity, identity, ((), frames), (0, 1, 2, 11, 12, 13, 96))
    compare(identity, lambda x: x % 2, ((), frames), (0, 1, 6, 96))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)

    rng = Random(814)
    pool = tuple(range(-9, 10)) + (huge, 2 * huge, -huge, 2**61 - 1)
    names = [name for name, _ in fields]
    for initial, score in (((), lambda x: x * x - 3), (fields, watched)):
        for trial in range(40):
            minimum = rng.choice((0, 1, 4, 12, 24))
            frames = []
            previous = None
            for _ in range(rng.randint(1, 9)):
                changed = rng.sample(names, rng.randrange(5)) if initial else ()
                edits = tuple((name, rng.choice(pool)) for name in changed)
                if previous is None or rng.randrange(3):
                    previous = tuple(rng.choices(pool, k=rng.randint(minimum, 64)))
                frames.append((edits, previous))
            sizes = (0, 1, rng.randint(1, minimum), minimum) if minimum else (0,)
            compare(score, rounded if trial % 2 else identity, (initial, tuple(frames)), sizes)
    print("Passed fixed cases and 80 seeded jobs.")


if __name__ == "__main__":
    main()
