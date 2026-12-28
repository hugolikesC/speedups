"""Differential checks against fresh evaluation of every position."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, k, payload):
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and actual == expected
    for row in actual:
        assert type(row) is tuple and all(type(x) is int for x in row)


def identity(x):
    return x


def watched(x, read):
    if x < 0:
        return x * x
    direction = read("switch")
    value = read("left" if (direction + x) % 2 else "right")
    if value < 0:
        return value - read("bias") + x
    return value + read("switch") // 3 - x


def collapse(x):
    return (x // 5) % 4 - 2


def focused():
    initial = (("switch", 0), ("left", 4), ("right", 4), ("bias", -1),
               ("other", 1), ("unused", 2), ("pad", 3), ("tail", 0))
    check(identity, identity, 0, ((), ()))
    check(watched, identity, 1, (initial, ()))
    check(identity, identity, 0, ((), (((), ()), ((), (-7,)))))
    check(watched, identity, 0, (initial, (((("bias", 2),), ()), ((), (2,)))))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    check(watched, identity, 1, (initial, (((), (0,)),)))

    huge = 1 << 301
    items = (0, 1, 2, -huge, 1, huge, 3, 0) * 12
    # A switch can change the next dependency while leaving a score equal.
    frames = (
        ((), items),
        ((("switch", 2),), items),
        ((("switch", 1),), items),
        ((("left", -20),), items),
        ((("bias", huge),), items[::-1]),
        ((("bias", huge),), items[::-1]),
        ((("right", -3), ("other", -1)), items),
        ((("tail", 1),), items),
        ((), items),
    )
    for k in (0, 1, 7, len(items)):
        check(watched, identity, k, (initial, frames))
        check(watched, collapse, k, (initial, frames))
        check(identity, identity, k, ((), (((), items), ((), items[::-1]))))
        check(identity, lambda x: 4, k, ((), (((), items),)))

    # Reusing an untracked permutation must stop on the next real edit.
    keys = tuple(range(96))
    shuffled = (((), keys), ((), keys[::-1]), ((("right", -1),), keys),
                ((), keys[1:] + keys[:1]), ((("switch", 2),), keys))
    for k in (0, 4):
        check(watched, identity, k, (initial, shuffled))
        check(collapse, identity, k, ((), (((), keys), ((), keys[::-1]))))

    def many_reads(x, read):
        return sum(read("bias") for _ in range(32)) + x * read("left")

    # A distinct prefix followed by cycles. Exhaust the read budget mid-frame.
    cycle = tuple(range(270)) * 5
    check(many_reads, identity, 0,
          (initial, (((), cycle), ((("left", -9),), cycle))))

    # Exercise rollover of both bounded dictionaries.
    wide = (0,) * 24 + tuple(range(4200))
    check(watched, collapse, 9, (initial, (((), wide), ((("left", -7),), wide))))
    check(lambda x: max(x, 24), identity, 0, ((), (((), tuple(range(4300))),)))


def randomized():
    rng = Random(57439)
    for use_fields in (False, True):
        initial = tuple((name, 0) for name in
                        ("switch", "left", "right", "bias", "extra", "other"))
        for i in range(48):
            k = (0, 1, 3, 12)[i % 4]
            frames = []
            for _ in range(rng.randrange(1, 10)):
                changes = ()
                if use_fields:
                    amount = rng.choice((0, 1, 1, 2, len(initial)))
                    changes = tuple((name, rng.randint(-4, 4))
                                    for name, _ in rng.sample(initial, amount))
                mode = rng.randrange(4)
                if frames and mode == 0:
                    items = frames[-1][1]
                elif frames and mode == 1:
                    items = frames[-1][1][::-1]
                else:
                    n = rng.randrange(k, 153)
                    items = tuple(rng.randrange(-2, 8 if mode == 2 else 500)
                                  for _ in range(n))
                frames.append((changes, items))
            payload = (initial if use_fields else (), tuple(frames))
            score = watched if use_fields else rng.choice((identity, collapse))
            check(score, rng.choice((identity, collapse)), k, payload)


if __name__ == "__main__":
    focused()
    randomized()
