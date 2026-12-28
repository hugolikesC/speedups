"""Standalone differential checks for short jobs and changes in locality."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        if initial:
            row = [post(score(item, state.__getitem__)) for item in items]
        else:
            row = [post(score(item)) for item in items]
        if k:
            order = sorted(range(len(row)), key=lambda pos: (-row[pos], pos))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(row))
    return tuple(replies)


def compare(score, post, payload):
    before = repr(payload)
    limit = min((len(items) for _, items in payload[1]), default=3)
    for k in sorted({0, min(1, limit), min(3, limit), limit}):
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for row in actual:
            assert type(row) is tuple and all(type(x) is int for x in row)
        assert actual == expected, (k, payload, actual, expected)
    assert repr(payload) == before


HUGE = 1 << 210
FIELDS = (("gate", 0), ("a", 2), ("b", -2), ("scale", 2), ("other", -7))


def identity(x):
    return x


def watched(x, read):
    lane = x % 5
    if lane == 0:
        return x
    if lane == 1:
        return x + read("a" if read("gate") % 2 else "b")
    if lane == 2:
        return x - read("a") - read("a")
    if lane == 3:
        return x * read("scale")
    return read("b")


def project(x):
    return x // 4 if x % 3 else 0


def fixed():
    example = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, example) == ((1, 0),)
    for score, initial in ((identity, ()), (watched, FIELDS)):
        compare(score, identity, (initial, ()))
        for row in ((), (-HUGE,), (5, 5), (3, 1, 3), (1,) * 19,
                    tuple(range(-13, 14)), (HUGE, -HUGE, 0, 0, HUGE) * 4):
            changes = (("gate", 1),) if initial else ()
            compare(score, project, (initial, ((changes, row),)))

    # Two levels of collisions, including a cold frame with only one raw value.
    ordered = tuple(range(24))
    repeated = (0, 1, 2, 3, 4, 5) * 3
    other = tuple(range(50, 74))
    frames = tuple(((), row) for row in (
        ordered, ordered[::-1], other, repeated, repeated[::-1], ordered, ordered))
    compare(lambda x: x % 3, project, ((), frames))
    compare(lambda x: x % 3, lambda raw: -7 * raw, ((), frames))
    compare(lambda x: -HUGE, identity, ((), frames))

    # Rebind conditional reads, edit a formerly selected field, then replace
    # the item population and later restore the original order.
    base = (1, 2, 3, 4, 5, 0, 1, 5, 10, 15, 20, 25)
    edits = (
        ((), base),
        ((("gate", 1),), base),
        ((("b", -HUGE),), base),
        ((("a", 17),), base),
        ((("other", 9),), base),
        ((("gate", 0), ("b", 18)), base),
        ((("a", -9),), base[::-1]),
        ((), other),
        ((), other[1:] + other[:1]),
        ((("scale", HUGE),), base),
        ((("gate", 0),), base),
        (FIELDS, base),
        ((), ()),
        ((("gate", 1),), ()),
        ((), base),
    )
    compare(watched, identity, (FIELDS, edits[:-3]))
    compare(watched, project, (FIELDS, edits))


def randomized():
    rng = Random(19)
    pool = (-HUGE, -8, -2, -1, 0, 1, 2, 3, 4, 5, 6, HUGE)
    for initial in ((), FIELDS):
        for _ in range(60):
            state = dict(initial)
            row = tuple(rng.choices(pool, k=rng.randint(4, 14)))
            frames = []
            for _ in range(rng.randint(1, 15)):
                changes = []
                if initial:
                    count = rng.choice((0, 1, 1, 2, len(initial)))
                    for name in rng.sample(tuple(state), count):
                        value = rng.choice(pool) if rng.randrange(4) else state[name]
                        changes.append((name, value))
                        state[name] = value
                choice = rng.randrange(6)
                if choice == 1:
                    row = tuple(reversed(row))
                elif choice == 2:
                    row = tuple(rng.choices(pool, k=rng.randint(1, 18)))
                elif choice == 3:
                    row = tuple(rng.sample(range(-100, 101), rng.randint(4, 16)))
                elif choice == 4:
                    row = row[1:] + (rng.choice(pool),)
                frames.append((tuple(changes), row))
            compare(watched if initial else identity, project, (initial, tuple(frames)))


if __name__ == "__main__":
    fixed()
    randomized()
