"""Fresh position-by-position evaluation and differential checks."""

from random import Random

from candidate import run


BIG = 1 << 280
INITIAL = (("mode", 0), ("a", 3), ("b", 3), ("scale", -2), ("far", 7))


def identity(x):
    return x


def watched(x, read):
    if x < 0:
        return x
    if x >= 100:
        return x + read("far")
    if x % 3 == 1:
        return x * read("scale")
    field = "b" if read("mode") % 2 else "a"
    return read(field) + read(field) - x


def plain(x):
    return x * x - 7 * x if x % 5 else -x


def bucket(x):
    return (x // 3) % 7 - 4


def fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def verify(score, post, payload, ks):
    kept = []
    for k in ks:
        expected = fresh(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple and got == expected, (payload, k, expected, got)
        for reply in got:
            assert type(reply) is tuple and all(type(i) is int for i in reply)
        kept.append((got, expected))
    assert all(got == expected for got, expected in kept)


def examples():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), identity), (INITIAL, watched)):
        verify(score, identity, (initial, ()), (0, 1))
        verify(score, identity, (initial, (((), ()),)), (0,))
        verify(score, identity, (initial, (((), (-BIG,)),)), (0, 1))
        for items in ((BIG, -1, -2, -BIG, BIG), (2,) * 129,
                      (BIG, -BIG, 0, 0) * 100, tuple(range(2048))):
            verify(score, identity, (initial, (((), items),)), (0, 1, 3, len(items)))

    order = (2, 0, -1, 2)
    edits = ((), (("mode", 1),), (("a", -BIG),), (("b", 0),),
             (("mode", 0), ("a", -1)))
    routed = INITIAL, tuple((change, order) for change in edits)
    assert run(watched, identity, 2, routed) == ((1, 0), (1, 0), (1, 0), (1, 2), (2, 1))
    verify(watched, identity, routed, (0, 1, 2, 4))
    verify(watched, bucket, routed, (0, 2))

    # A direct batch can depend on a field that has no subscriptions.
    far = tuple(range(100, 200))
    frames = (((), tuple(range(-50, 0))), ((), far), ((("far", -BIG),), far),
              ((), far), ((("far", -BIG),), far), ((), far[::-1]), ((), order))
    verify(watched, identity, (INITIAL, frames), (0, 1, 4))
    verify(watched, bucket, (INITIAL, frames), (0, 2))
    verify(watched, identity, (INITIAL, (((), order), ((("a", BIG),), ()),
                                         ((), order), ((), ()), ((), (2,)))), (0,))


def randomized():
    rng = Random(174)
    names = tuple(dict(INITIAL))
    pool = (-BIG, BIG, 0, 1, -1, -2, 2, 3, 4, 100, 103)
    for initial, score in (((), plain), (INITIAL, watched)):
        for job in range(40):
            frames = []
            for f in range(1 if job % 4 == 0 else 8):
                changes = ()
                if initial:
                    keys = rng.sample(names, rng.randrange(len(names) + 1))
                    changes = tuple((name, rng.choice(pool)) for name in keys)
                n = rng.choice((1, 7, 8, 16, 56, 64, 65, 80, 121, 175))
                if f and rng.randrange(3) == 0:
                    items = frames[-1][1][::rng.choice((1, -1))]
                elif rng.randrange(2):
                    items = tuple(rng.choice(pool) for _ in range(n))
                else:
                    items = tuple(rng.sample(range(-300, 300), n))
                frames.append((changes, items))
            smallest = min(len(items) for _, items in frames)
            verify(score, rng.choice((identity, bucket)), (initial, tuple(frames)),
                   (0, 1, rng.randint(1, smallest), smallest))


if __name__ == "__main__":
    examples()
    randomized()
