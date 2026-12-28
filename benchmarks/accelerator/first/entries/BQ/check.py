"""Differential checks against per-position evaluation and a full order."""

from random import Random

from candidate import run


HUGE = 1 << 250
BINS = tuple("column" + str(i) for i in range(16))


def identity(x):
    return x


def oracle(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        for name, replacement in changes:
            state[name] = replacement
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            ordered = sorted(enumerate(values), key=lambda pair: (-pair[1], pair[0]))
            replies.append(tuple(i for i, value in ordered[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload, ks):
    saved = []
    for k in ks:
        expected = oracle(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert actual == expected, (k, actual, expected)
        saved.append((actual, expected))
    assert all(actual == expected for actual, expected in saved)


def conditional(x, read):
    if x % 5 == 0:
        return x
    if x % 5 == 1:
        name = "left" if read("gate") == 0 else "right"
        return read(name) + read(name) - x
    first = read(BINS[x % 16])
    return first + read(BINS[(x + first) % 16])


def initial():
    return (("gate", 0), ("left", 6), ("right", 6)) + tuple((s, 0) for s in BINS)


def edge_cases():
    compare(identity, identity, ((), ()), (0,))
    compare(conditional, identity, (initial(), ()), (0,))
    compare(identity, identity, ((), (((), ()), ((), ()))), (0,))
    compare(identity, identity, ((), (((), (-HUGE,)),)), (0, 1))
    single = initial(), (((("left", -HUGE),), (1,)),)
    compare(conditional, identity, single, (0, 1))
    sample = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, sample) == ((1, 0),)
    compare(identity, identity, sample, (0, 1, 2, 3))
    row = (-3, HUGE, 0, -HUGE, HUGE, -3, 2, 8)
    plain = ((), (((), row), ((), row), ((), row[::-1])))
    compare(lambda x: x * x, lambda v: -v, plain, (0, 1, 4, 8))
    compare(lambda x: -x, lambda v: -HUGE, plain, (0, 1, 3, 8))

    # A committed change on an empty frame and a branch switch with equal output.
    items = (1, 1, 2, 0, -4, 4, 3, -HUGE, 11, 15, 5, 5)
    edits = ((), (("gate", 1),), (("left", 300),), (("right", -HUGE),),
             (("right", -HUGE),), (("gate", 0), ("left", -HUGE)),
             (("left", HUGE),), ((BINS[2], 1), (BINS[3], -9)),
             ((BINS[3], 7),), (("gate", 1),), ())
    frames = tuple((edit, tuple(list(items))) for edit in edits)
    compare(conditional, identity, (initial(), frames), (0, 1, 2, 3, 4, 12))
    extra = ((("right", 50),), ())
    compare(conditional, identity, (initial(), frames + (extra, ((), (1,)))), (0,))

    # Two broad invalidations, a new vector and a no-op run.
    def shared(x, read):
        return x * read("gate") - read("left")

    dense = tuple(((("gate", v),), items) for v in (1, -1, 2, 0, 43, -HUGE))
    same = (((("left", 0),), items[::-1]),) * 5
    compare(shared, identity, (initial(), dense + same), (0, 1, 2, 7, 12))
    compare(lambda x, read: -x, identity, (initial(), dense), (0, 1, 2))


def column(x, read):
    return read(BINS[x % 16])


def rank_cases():
    # Entries at the cutoff tie, overtake and drop. Multiple exits exhaust
    # the reserve before later changes use a different cutoff.
    edits = ((), ((15, 1),), ((3, 1), (0, -2)), ((0, 1),),
             ((0, -2), (3, -2), (15, -2)), ((14, HUGE), (2, HUGE)),
             ((0, HUGE), (15, HUGE)), ((6, HUGE),), ((2, -HUGE),),
             tuple((i, HUGE) for i in range(16)), ((4, HUGE + 1),))
    frames = tuple((tuple((BINS[i], v) for i, v in edit), tuple(range(16)))
                   for edit in edits)
    compare(column, identity, (initial(), frames), range(17))
    items = tuple(range(256))
    sparse = (((), items),) + tuple((((BINS[t % 16], t),), items) for t in range(1, 48))
    compare(column, identity, (initial(), sparse), (0, 1, 8, 31, 128, 256))


def random_cases(seed):
    rng = Random(seed)
    names = tuple(name for name, _ in initial())
    for trial in range(60):
        size = rng.choice((1, 7, 8, 9, 16, 32, 49))
        frames = []
        for t in range(rng.randint(4, 22)):
            if t == 0 or rng.randrange(13) == 0:
                items = tuple(rng.randint(-22, 22) for _ in range(size))
            count = rng.choice((0, 1, 1, 2, 3, 6, len(names)))
            changes = tuple((name, rng.choice((-HUGE, -2, -1, 0, 0, 1, 2, HUGE)))
                            for name in rng.sample(names, count))
            frames.append((changes, items))
        ks = (0, 1, max(1, size // 4), rng.randint(1, size), size)
        watched = initial(), tuple(frames)
        compare(conditional, lambda v: (v * v) % 7 - 3, watched, ks)
        compare(column, identity, watched, ks)
        plain = (), tuple(((), items) for _, items in frames)
        compare(lambda v: -v * 3, lambda v: v // 7, plain, ks)


if __name__ == "__main__":
    edge_cases()
    rank_cases()
    random_cases(1)
    random_cases(2)
    print("All differential checks passed.")
