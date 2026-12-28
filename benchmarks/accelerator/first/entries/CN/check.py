"""Differential checks against an independent per-position interpreter."""

from random import Random

import candidate


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    out = []
    for changes, items in frames:
        for key, value in changes:
            state[key] = value
        if initial:
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        else:
            values = tuple(post(score(x)) for x in items)
        if k:
            positions = sorted(range(len(values)), key=lambda j: (-values[j], j))
            out.append(tuple(positions[:k]))
        else:
            out.append(values)
    return tuple(out)


def check(score, post, payload, ks):
    before = repr(payload)
    for k in ks:
        want = direct(score, post, k, payload)
        got = candidate.run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in got)
        assert got == want, (k, payload, got, want)
        assert repr(payload) == before


def identity(x):
    return x


def watched(x, read):
    if x == 0:
        return read("right" if read("switch") else "left")
    if x < 0:
        return -x
    return x * read("scale") + read("shift") + read("shift")


def half(x):
    return x // 2


def focused():
    hand = ((), (((), (4, 7, 4)),))
    assert candidate.run(identity, identity, 2, hand) == ((1, 0),)
    check(identity, identity, hand, (0, 1, 2, 3))
    fields = (("left", 4), ("right", 3), ("switch", 0), ("scale", 1),
              ("shift", -2), ("idle", 0))
    for score, initial in ((watched, fields), (identity, ())):
        check(score, half, (initial, ()), (0, 1))
        check(score, half, (initial, (((), ()),)), (0,))
        check(score, half, (initial, (((), (0,)),)), (0, 1))
    check(watched, half, (fields, (((("left", 12),), ()), ((), (0,)), ((), ()))), (0,))

    # A newly read branch initially preserves the rounded answer. Later
    # changes to that branch must reach every occurrence of key zero.
    items = tuple(range(32)) + (0, -1, 0, 7, 0)
    patches = ((), (("idle", 1),), (("idle", 1),), (("right", 5),),
               (("switch", 1),), (("left", -2),), (("right", 90),),
               (("switch", 0), ("left", 800)), (("shift", -11),),
               (("scale", -(1 << 218)),), ())
    frames = tuple((patch, tuple(list(items))) for patch in patches)
    frames += (((), items[::-1]), ((("scale", 1),), items), ((), items))
    check(watched, half, (fields, frames), (0, 1, 6, len(items)))

    huge = 1 << 260
    row = tuple(range(-20, 20))
    overlap = (huge,) + row[1:-1] + (-huge,)
    repeats = (7, 7, -huge, 7) * 12
    rows = (row, row[::-1], overlap, row, repeats, repeats, repeats[::-1], row)
    check(identity, half, ((), tuple(((), keys) for keys in rows)), (0, 1, 3, 40))
    check(identity, lambda v: -huge, ((), tuple(((), keys) for keys in rows)), (0, 1, 7))
    # The same keys have different answers in a fresh job.
    check(watched, identity, (fields, (((), items), ((("switch", 1),), items))), (0, 2))


def randomized():
    rng = Random(137)
    names = ("switch", "left", "right", "shift", "scale", "idle")
    pool = tuple(range(-7, 16)) + (-(1 << 194), 1 << 180)
    for watch in (False, True):
        for _ in range(36):
            initial = tuple((name, rng.choice(pool)) for name in names) if watch else ()
            frames = []
            items = ()
            for j in range(rng.randint(1, 13)):
                if not j or rng.randrange(4) == 0:
                    n = rng.choice((0, 1, 6, 15, 16, 17, 33, 64))
                    items = tuple(rng.choices(pool, k=n))
                elif rng.randrange(5) == 0:
                    items = items[::-1]
                changes = ()
                if watch:
                    count = rng.choice((0, 0, 1, 1, 1, 2, 6))
                    changes = tuple((name, rng.choice(pool)) for name in rng.sample(names, count))
                frames.append((changes, items))
            size = min(len(row) for _, row in frames)
            ks = (0, 1, rng.randint(1, size), size) if size else (0,)
            check(watched if watch else identity, half, (initial, tuple(frames)), ks)


if __name__ == "__main__":
    focused()
    randomized()
    print("PASS focused checks and 72 seeded jobs against direct evaluation")
