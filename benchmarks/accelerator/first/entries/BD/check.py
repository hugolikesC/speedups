"""Differential checks for complete replies from one fresh job."""

from random import Random
from sys import hash_info

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        values = []
        for item in items:
            raw = score(item, lambda key: state[key]) if initial else score(item)
            values.append(post(raw))
        if k:
            ranked = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(ranked[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def same(score, post, payload, sizes):
    for k in sizes:
        expected = reference(score, post, k, payload)
        observed = run(score, post, k, payload)
        assert type(observed) is tuple
        for row in observed:
            assert type(row) is tuple and all(type(i) is int for i in row)
        assert observed == expected, (k, len(observed))


def identity(item):
    return item


def watched(item, read):
    if item < 0:
        return -item
    if read("side") % 2:
        return item + read("right") + read("right")
    return item + read("left")


def tied(value):
    return value % 7 - 4


def boundaries():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    same(identity, identity, ((), ()), (0, 1))
    same(identity, tied, ((), (((), ()), ((), ()), ((), (-1,)), ((), ()))), (0,))
    huge = 1 << 370
    same(identity, identity, ((), (((), (-huge,)),)), (0, 1))
    seq = (huge, -2, huge, -huge, -1, 3, -1)
    same(identity, identity, ((), (((), seq), ((), seq))), (0, 1, 2, 5, 7))
    same(identity, lambda x: -huge, ((), (((), seq),)), (0, 1, 2, 7))

    initial = (("left", 6), ("right", 3), ("side", 0))
    same(watched, tied, (initial, ()), (0, 2))
    same(watched, identity, (initial, (((("left", huge),), ()), ((), (1,)))), (0,))
    # A branch switch can leave all answers equal until a later field edit.
    items = (1, -3, 4, -1, 4, 1) * 72
    revisions = ((), (("side", 1),), (("right", huge),), (),
                 (("left", -huge),), (("side", 0),), (("side", 0),))
    frames = tuple((edit, items) for edit in revisions)
    same(watched, identity, (initial, frames), (0, 1, 7, len(items)))


def routes():
    for n in (1, 15, 16, 80, 255, 256, 257, 2048):
        items = tuple(range(n))
        same(identity, tied, ((), (((), items),)), (0, 1, n))
    # Exercise both levels of sharing, each alone, and a misleading prefix.
    change = (0,) * 16 + tuple(range(1, 289))
    late = (1, 2) * 40 + tuple(range(2, 702)) * 2
    rows = (tuple(range(900)), (0,) * 640, tuple(range(8)) * 96,
            tuple(range(64)) * 8, tuple(range(16)) + tuple(range(1024)),
            change, late, late, tuple(reversed(late)))
    data = ((), tuple(((), row) for row in rows))
    for score in (identity, lambda x: x % 3, lambda x: max(0, x - 16),
                  lambda x: max(0, x - 80)):
        same(score, tied, data, (0, 1, 5, 256))
    # Different integers with the same hash still require exact answers.
    colliding = tuple(x * hash_info.modulus for x in ((0, 1) * 40 + tuple(range(560))))
    same(identity, identity, ((), (((), colliding),)), (0, 1, 5))


def random_jobs():
    rng = Random(731)
    for active in (False, True):
        for _ in range(30):
            minimum = rng.choice((0, 1, 9, 260))
            initial = (("side", 1), ("left", -3), ("right", 2)) if active else ()
            frames = []
            for _ in range(rng.randrange(1, 7)):
                updates = tuple((key, rng.randrange(-9, 10)) for key, _ in initial
                                if rng.randrange(3) == 0)
                span = rng.choice((1, 3, 16, 1024))
                length = minimum + rng.randrange(120)
                items = tuple(rng.randrange(-span, span) for _ in range(length))
                if frames and rng.randrange(4) == 0:
                    items = frames[-1][1]
                frames.append((updates, items))
            sizes = (0, 1, minimum) if minimum else (0,)
            same(watched if active else identity, tied, (initial, tuple(frames)), sizes)


if __name__ == "__main__":
    boundaries()
    routes()
    random_jobs()
    print("Differential checks passed")
