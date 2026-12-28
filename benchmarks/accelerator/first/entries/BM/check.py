"""Differential checks for complete jobs, with fresh work at every position."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(positions[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, payload, ranks):
    for k in ranks:
        expected = reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        for row in got:
            assert type(row) is tuple
            assert all(type(value) is int for value in row)
        assert got == expected, (k, got, expected)


def identity(x):
    return x


def watch(x, read):
    if x % 7 == 0:
        return -x
    if x % 5 == 0:
        return read("offset") + read("offset") + x
    lane = "left" if (x + read("switch")) % 2 else "right"
    y = read(lane)
    return x + y if y > 0 else read("scale") * x - y


def band(x):
    return 3 - abs(x % 11 - 4)


INITIAL = (("switch", 1), ("left", 4), ("right", 4), ("scale", -2), ("offset", 0))
BIG = 1 << 407


def edges():
    example = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, example) == ((1, 0),)
    check(identity, identity, ((), ()), (0, 1))
    check(watch, band, (INITIAL, ()), (0, 4))
    check(identity, band, ((), (((), ()), ((), ()), ((), (-BIG,)))), (0,))
    check(watch, identity, (INITIAL, (((("left", BIG),), (1,)),)), (0, 1))
    tied = (-BIG, BIG, 0, -2, 2) * 9
    check(identity, abs, ((), (((), tied), ((), tied[::-1]))), (0, 1, 5, len(tied)))
    check(identity, lambda x: -BIG, ((), (((), tied),)), (0, 1, 17))


def switches():
    items = (2, 2, 1, 5, 7, 12, -6, BIG) * 12
    frames = (
        ((), items),
        ((("switch", 0),), items),  # Equal results, different field reads.
        ((("right", -1),), items),
        ((("left", -BIG), ("offset", BIG)), items[::-1]),
        ((("scale", 0),), ()),
        ((("offset", BIG),), items),
        ((("switch", 1), ("scale", -3), ("right", 9)), items),
        ((), items),
    )
    check(watch, identity, (INITIAL, frames), (0,))
    check(watch, band, (INITIAL, frames[:4] + frames[5:]), (0, 1, 8, 96))

    # An earlier direct calculation can seed a lookup without read traces.
    scan = tuple(range(-50, 87))
    shifted = scan[4:] + scan[:4]
    frames = (((), scan), ((), shifted), ((("left", 1),), shifted),
              ((("switch", 0),), scan), ((("right", -12),), scan))
    check(watch, identity, (INITIAL, frames), (0, 1, 17))
    check(lambda x: x % 4, abs, ((), tuple(((), xs) for _, xs in frames)), (0, 3))


def limits():
    def long_read(x, read):
        if x == 1:
            for _ in range(8200):
                read("offset")
            return read("left")
        return x

    items = (1,) + (2,) * 15
    frames = (((), items), ((("left", -42),), items))
    check(long_read, identity, (INITIAL, frames), (0, 1))

    # A repetitive prefix followed by disjoint tails fills both dictionaries.
    a = (1,) * 64 + tuple(range(1984))
    b = (2,) * 64 + tuple(range(1984, 3968))
    long = (BIG, -BIG) + a + b[::-1]
    frames = tuple(((), xs) for xs in (a, b, long, b, a))
    check(identity, band, ((), frames), (0, 1, 9))
    check(watch, band, (INITIAL, (((), long),)), (0, 1, 79, len(long)))


def randomized():
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), identity), (INITIAL, watch)):
            for k in (0, 1, 4, 16):
                frames = []
                prev = ()
                for step in range(36):
                    n = max(k, rng.choice((0, 1, 15, 16, 25, 63, 64, 75, 265)))
                    if step and step % 5 == 1:
                        items = prev
                    elif step % 4 == 0:
                        items = tuple(range(-n // 2, -n // 2 + n))
                    else:
                        pool = (BIG, -BIG, 1, 2, -3, 0) + tuple(range(rng.choice((3, 80))))
                        items = tuple(rng.choice(pool) for _ in range(n))
                    count = rng.randrange(len(initial) + 1)
                    changes = tuple((name, rng.choice((0, 1, -4, BIG, -BIG)))
                                    for name, _ in rng.sample(initial, count))
                    frames.append((changes, items))
                    prev = items
                check(score, band, (initial, tuple(frames)), (k,))


if __name__ == "__main__":
    edges()
    switches()
    limits()
    randomized()
