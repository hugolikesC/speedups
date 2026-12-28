"""Differential checks of every returned value and ranked position."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    results = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            pairs = sorted((-v, i) for i, v in enumerate(values))
            results.append(tuple(i for _, i in pairs[:k]))
        else:
            results.append(tuple(values))
    return tuple(results)


def verify(score, post, k, initial, frames):
    payload = initial, tuple(frames)
    expected = direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and len(actual) == len(expected)
    for t, (got, want) in enumerate(zip(actual, expected)):
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == want, (t, k, got, want)
    return actual


def identity(x):
    return x


def plain(x):
    return (x % 7 - 2) * x


def bucket(x):
    return x // 3


def watched(x, read):
    if x < 0:
        return -x
    if x % 4 == 0:
        return read("a") + x - read("a") // 2
    source = "b" if read("switch") % 2 else "c"
    partial = read(source) + x
    return partial if partial % 3 else partial + read("a")


def zones(x, read):
    if x < 32:
        return read("b" if read("switch") else "a")
    if x < 64:
        return read("peak")
    if x < 96:
        return read("c")
    return -3


def hand():
    assert verify(identity, identity, 2, (), [((), (4, 7, 4))]) == ((1, 0),)
    assert verify(identity, bucket, 0, (), []) == ()
    assert verify(identity, bucket, 0, (), [((), ())]) == ((),)
    fields = (("a", 5), ("b", 4), ("c", 0), ("switch", 0), ("peak", 30))
    assert verify(zones, bucket, 1, fields, []) == ()
    assert verify(zones, bucket, 0, fields, [((("a", -5),), (0,))]) == ((-2,),)
    assert verify(zones, bucket, 1, fields, [((), (1,))]) == ((0,),)
    blank = [((("a", -4),), ()), ((), (0, 1)), ((("switch", 1),), ()), ((), (0, 1))]
    assert verify(zones, bucket, 0, fields, blank) == ((), (-2, -2), (), (1, 1))

    # The branch switches without changing the first block's final values.
    # Its next edit changes a loser, then ties the cutoff at an earlier ID.
    row = tuple(range(97))
    updates = ((), (("switch", 1),), (("a", 90),), (("b", 12),),
               (("b", 30),), (("c", 30),), (("peak", 35),),
               (("switch", 0), ("a", 36)), (("b", 100),), (("a", 36),))
    frames = [(u, tuple(list(row))) for u in updates]
    assert verify(zones, bucket, 2, fields, frames) == (
        (32, 33), (32, 33), (32, 33), (32, 33), (0, 1),
        (0, 1), (32, 33), (0, 1), (0, 1), (0, 1))
    verify(zones, bucket, 0, fields, frames)
    verify(zones, bucket, 97, fields, frames)


def boundaries():
    huge = 1 << 317
    block = (huge, -huge, -2, -1) * 15
    almost = block[:-1] + (huge + 1,)
    overflow = (0, 1) * 9 + tuple(range(330)) + (0, 1, 2)
    forward = tuple(range(74))
    rows = (forward, forward[::-1], forward[:20], block, almost, overflow,
            overflow, (7,) * 31, (-huge,) * 4, tuple(range(2048)),
            tuple(range(2049)), (2, 3, 4, 2), block)
    fields = (("a", 0), ("b", huge), ("c", -huge), ("switch", 1))
    for k in (0, 1, 4):
        verify(plain, bucket, k, (), [((), row) for row in rows])
        frames = [((("switch", i),) if i % 3 == 0 else (), row)
                  for i, row in enumerate(rows)]
        verify(watched, bucket, k, fields, frames)


def randomized(seed):
    rng = Random(seed)
    fields = (("a", 5), ("b", -9), ("c", 20), ("switch", 1), ("unused", -3))
    names = [name for name, _ in fields]
    for trial in range(64):
        k = rng.choice((0, 0, 1, 2, 5, 8))
        rows = []
        edits = []
        for _ in range(rng.randint(1, 10)):
            n = rng.choice((k, 9, 11, 12, 16, 32, 33, 64, 81))
            action = rng.randrange(6)
            if rows and action < 2:
                row = rows[-1]
            elif rows and action == 2:
                row = rows[-1][::-1]
            elif action == 3:
                row = tuple(rng.choices(range(-3, 4), k=n))
            else:
                row = tuple(rng.sample(range(-20, 180), n))
            rows.append(row)
            selected = rng.sample(names, rng.randrange(4))
            edits.append(tuple((s, rng.randint(-7, 7)) for s in selected))
        verify(plain, bucket, k, (), [((), row) for row in rows])
        verify(watched, bucket, k, fields, zip(edits, rows))


if __name__ == "__main__":
    hand()
    boundaries()
    randomized(1)
    randomized(2)
    print("Hand checks, boundary cases and 256 randomized jobs passed.")
