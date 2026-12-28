"""Differential tests against full positional scoring and full stable ordering."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            if initial:
                raw = score(item, lambda name: fields[name])
            else:
                raw = score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, payload):
    frames = payload[1]
    shortest = min((len(items) for _, items in frames), default=3)
    for k in sorted({0, min(shortest, 1), min(shortest, 3), shortest}):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for reply in actual:
            assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert actual == expected, (payload, k, expected, actual)


def identity(value):
    return value


def group(value):
    return value // 5


def plain(item):
    return item * item - 8


def branch(item, read):
    if item < 0:
        return item
    if item == 0:
        name = "left" if read("gate") % 2 else "right"
        return read(name) + read(name)
    return item + read("adjust")


def fixed():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    huge = 2**190
    initial = (("gate", 1), ("left", 2), ("right", -huge),
               ("adjust", 0), ("idle", 3))
    check(branch, identity, (initial, (((("gate", 0),), (0,)),)))
    for score, state in ((plain, ()), (branch, initial)):
        check(score, identity, (state, ()))
        for items in ((), (0,), (1,), (-huge,), (-1, -2) * 40,
                      (-huge, huge, 0, 4, 0, -4), (3,) * 40):
            check(score, group, (state, (((), items),)))
        check(score, identity, (state, (((), ()), ((), ()), ((), (0,)))))
    # At the third rank the new tie at position zero beats both later sixes.
    row = (0, 9, 8, 6, 6, -1, -2, 1)
    frames = (
        ((), row),
        ((("idle", 4),), row),
        ((("left", 3),), row),
        ((("gate", 0),), row),
        ((("left", huge),), row),
        ((("right", 4),), row),
        ((("gate", 1), ("right", -5)), row),
        ((("left", huge),), row[::-1]),
        ((("adjust", huge),), row),
        ((("adjust", -huge),), row),
        ((("adjust", -huge),), row),
    )
    check(branch, identity, (initial, frames))
    check(branch, group, (initial, frames))
    assert run(branch, identity, 3, (initial, frames))[2] == (1, 2, 0)
    # A loser changes below the cutoff and must still be current after reordering.
    check(branch, identity, (initial, (
        ((), row), ((("left", 1),), row), ((), (0, 1, -1, -2)),
    )))
    absent = ((), row[1:])
    check(branch, identity, (initial, (
        ((), row), absent, ((("left", 17),), row[1:]), ((), row),
        ((("gate", 0),), ()), ((("right", huge),), ()), ((), row),
    )))
    check(plain, group, ((), tuple(((), row[i:] + row[:i]) for i in range(len(row)))))


NAMES = tuple("slot" + str(n) for n in range(13))


def mixed(item, read):
    if item % 7 == 0:
        return item
    index = item % len(NAMES)
    base = read(NAMES[index])
    if base % 2:
        return item - base + read(NAMES[(index + 3) % len(NAMES)])
    if item % 3:
        return read(NAMES[index]) + read("common")
    return base


def randomized():
    rng = Random(517)
    pool = tuple(range(-21, 23)) + (2**130, -(2**230))
    names = NAMES + ("common", "idle")
    for i in range(100):
        state = tuple((name, rng.choice(pool)) for name in names)
        size = rng.choice((1, 4, 9, 16, 37, 64))
        items = tuple(rng.choices(pool, k=size))
        frames = []
        for _ in range(18):
            count = rng.choice((0, 1, 1, 2, 4, len(names)))
            changes = tuple((name, rng.choice(pool)) for name in rng.sample(names, count))
            action = rng.randrange(9)
            if action == 0:
                items = tuple(rng.choices(pool, k=size))
            elif action == 1:
                items = items[1:] + (rng.choice(pool),)
            elif action == 2:
                items = items[::-1]
            elif action == 3:
                items = (rng.choice(pool),) * size
            elif action == 4:
                items = items[:max(1, len(items) // 4)]
            frames.append((changes, items))
        post = identity if i % 2 else group
        check(mixed, post, (state, tuple(frames)))
        check(plain, post, ((), tuple(((), items) for _, items in frames)))


if __name__ == "__main__":
    fixed()
    randomized()
    print("PASS fixed cases and 100 seeded streams per arity against full recomputation")
