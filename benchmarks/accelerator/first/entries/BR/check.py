"""Compare complete immutable replies with a position-by-position evaluator."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for assignments, items in frames:
        for field, value in assignments:
            state[field] = value
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            ranked = sorted(enumerate(values), key=lambda pair: (-pair[1], pair[0]))
            answers.append(tuple(index for index, value in ranked[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, initial, frames):
    payload = initial, frames
    n = min((len(items) for _, items in frames), default=1)
    for k in sorted({0, min(n, 1), min(n, 2), n // 2, n}):
        expected = reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in got)
        assert got == expected, (k, payload, expected, got)


def identity(x):
    return x


def plain(x):
    return x * x - 7 * x


def watch(x, read):
    if x % 4 == 0:
        return x
    if x % 4 == 1:
        return read("right" if read("switch") else "left")
    if x % 4 == 2:
        return read("base") + read("base") - x
    return read("left") + x if read("base") < 0 else x - read("right")


def post(x):
    return -(x % 13)


BIG = (1 << 431) + 23
INITIAL = (("switch", 0), ("left", -1), ("right", -1), ("base", 0), ("idle", 0))


def targeted():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for score, initial in ((plain, ()), (watch, INITIAL)):
        compare(score, identity, initial, ())
        for items in ((), (-BIG,), (BIG, -BIG, 0) * 10, tuple(range(23))):
            first = (("base", -BIG),) if initial else ()
            compare(score, identity, initial, ((first, items),))
            frames = tuple((first if i % 3 else (), tuple(int(str(x)) for x in items))
                           for i in range(48))
            compare(score, post, initial, frames)
    batches = ((5, -BIG, 5, 3), (3, 5, 8, 5), (8, 5, -BIG), (7, 8, 6), (6, 7))
    compare(plain, post, (), tuple(((), items) for items in batches))
    # An unobserved write, then a branch change with equal output, then
    # a change to the newly used field. Include a promotion onto a cutoff tie.
    writes = ((), (("idle", 1),), (), (("idle", 1),), (("switch", 1),),
              (("right", -3),), (("right", 4),), (("left", BIG),),
              (("right", BIG), ("base", -BIG)), (("base", -BIG), ("right", BIG)),
              (("switch", 0), ("left", -1)), (("switch", 1),), (("right", -3),))
    for items in ((1, 4, 1, 0), (1,), (1, 5, 9), (2, -1, 1, 8, 2) * 5):
        frames = tuple((change, items) for change in writes)
        compare(watch, identity, INITIAL, frames)
        compare(watch, post, INITIAL, frames)
    # Empty frames still assign values. Replaying an older assignment can
    # undo a different assignment made while the position order changed.
    compare(watch, identity, INITIAL, (
        ((("left", BIG),), (1, 0)), ((("left", 8),), ()), ((), (0, 1)),
        ((("left", BIG),), (0, 1)), ((("left", 8),), (1, 0)), ((), (0, 1)),
        ((("left", BIG),), (0, 1)), ((("left", BIG),), (0, 1))))


def randomized(seed):
    rng = Random(seed)
    pool = tuple(range(-8, 10)) + (-BIG, BIG)
    names = [name for name, _ in INITIAL]
    for score, initial in ((plain, ()), (watch, INITIAL)):
        for _ in range(60):
            frames = []
            n = rng.choice((1, 2, 6, 16, 29))
            items = tuple(rng.choices(pool, k=n))
            changes = ()
            for _ in range(rng.randrange(1, 21)):
                if rng.randrange(5) == 0:
                    items = tuple(rng.choices(pool, k=n + rng.randrange(3)))
                if initial and rng.randrange(4):
                    updates = rng.sample(names, rng.choice((0, 0, 1, 1, 2, 5)))
                    changes = tuple((name, rng.choice(pool)) for name in updates)
                frames.append((changes, items))
            compare(score, rng.choice((identity, post)), initial, tuple(frames))


if __name__ == "__main__":
    targeted()
    randomized(1)
    randomized(2)
    print("Differential checks passed.")
