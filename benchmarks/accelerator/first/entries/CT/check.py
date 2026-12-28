"""Differential checks using fresh state and a full sort of every frame."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            if initial:
                value = score(item, lambda name: state[name])
            else:
                value = score(item)
            values.append(post(value))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, payload, ranks):
    for k in ranks:
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(frame) is tuple and all(type(i) is int for i in frame)
                   for frame in actual)
        assert actual == expected, (k, [i for i, pair in enumerate(zip(actual, expected))
                                       if pair[0] != pair[1]])


def identity(x):
    return x


def watched(x, read):
    if x % 8 == 0:
        return -x
    if x % 4 == 1:
        side = "left" if read("switch") < 0 else "right"
        return x + read(side) - 2 * read(side)
    return x * read("scale")


def display(x):
    return (x % 13) - 6


def basic():
    fields = (("switch", -1), ("left", 4), ("right", 9), ("scale", -3))
    for initial, score in (((), identity), (fields, watched)):
        check(score, identity, (initial, ()), (0, 1))
        check(score, identity, (initial, (((), ()), ((), (-1,)), ((), ()))), (0,))
        check(score, identity, (initial, (((), (17,)),)), (0, 1))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    huge = 1 << 413
    tied = (huge, -huge, 0, -2, -1, 5, 5, 10) * 80
    tail = (5,) * 64 + (6, 6, 5, 9) + (-1,) * 300 + (6, 9)
    for items in (tied, tail, (4,) * 300, tuple(range(700)), tuple(range(700, 0, -1))):
        check(identity, identity, ((), (((), items),)), (0, 1, 2, 5, 12, len(items)))


def edits():
    fields = (("switch", -1), ("left", 4), ("right", 9), ("scale", -3), ("noise", 2))
    block = tuple(range(-8, 8)) * 24
    edits = ((), (("noise", 3),), (("noise", 6),), (("switch", 0),), (("right", -90),),
             (("left", 70),), (("right", -90),), (("scale", 2),),
             (("switch", -1), ("left", -5)), (("noise", 4),), (("noise", 5),),
             (("left", 0),), (("scale", 0), ("right", 7)))
    frames = tuple((changes, block) for changes in edits)
    check(watched, identity, (fields, frames), (0, 1, 3, 14, len(block)))
    check(watched, display, (fields + tuple((str(i), i) for i in range(140)), frames),
          (0, 7))
    # A new suffix after an all-hit prefix must be scored, even on a no-op edit.
    more = (((), block), ((), block[::-1]), ((("left", 4),), block[:-1] + (101,)),
            ((("scale", 8),), ()), ((), block))
    check(watched, identity, (fields, more), (0,))
    # The cached items read nothing. The directly scored frame does read scale.
    quiet = tuple(range(0, 64, 8)) * 8
    mixed = (((), quiet), ((("noise", 3),), quiet), ((), tuple(range(128))),
             ((("scale", 10),), tuple(range(128))), ((), block))
    check(watched, identity, (fields, mixed), (0, 5))


def boundaries():
    check(identity, display, ((), (((), tuple(range(8)) * 16),)), (0, 3))
    check(lambda x: x % 4, display, ((), (((), tuple(range(128))),)), (0, 3))
    for size in (31, 32, 63, 64, 257, 4096, 4097):
        items = tuple(i % 7 for i in range(size))
        check(identity, display, ((), (((), items),)), (0, 2, size))
    # Repeated raw scores from distinct keys, then a misleading constant prefix.
    streams = (tuple(range(500)), (11,) * 32 + tuple(range(600, 1100)))
    check(display, lambda v: -(v * v), ((), tuple(((), x) for x in streams)),
          (0, 1, 6))
    # More admissions at both stages than fit in one generation.
    frames = tuple(((), (base,) * 32 + tuple(range(base, base + 220)) * 4)
                   for base in range(0, 11000, 500))
    check(identity, display, ((), frames), (0, 3))
    batches = tuple(((), tuple(range(1000 * j, 1000 * j + 800))) for j in range(12))
    check(lambda x: x // 2, display, ((), batches), (0, 4))


def random_cases():
    rng = Random(73241)
    names = ("left", "right", "switch", "scale", "noise")
    for trial in range(70):
        initial = tuple((key, rng.randrange(-5, 6)) for key in names) if trial % 2 else ()
        frames = []
        for _ in range(rng.randrange(2, 13)):
            edits = rng.sample(names, rng.randrange(4)) if initial else ()
            changes = tuple((key, rng.randrange(-4, 5)) for key in edits)
            n = rng.choice((9, 35, 80, 160, 340))
            width = rng.choice((2, 6, 9, 50, 1000))
            items = tuple(rng.randrange(-width, width) for _ in range(n))
            if frames and rng.randrange(6) == 0:
                items = frames[-1][1]
            frames.append((changes, items))
        k = rng.randint(1, min(len(items) for _, items in frames))
        check(watched if initial else identity, rng.choice((identity, display)),
              (initial, tuple(frames)), (0, k))


if __name__ == "__main__":
    basic()
    edits()
    boundaries()
    random_cases()
    print("Passed deterministic cases and 70 seeded jobs against full recomputation.")
