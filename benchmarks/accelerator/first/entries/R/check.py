"""Differential checks against independent per-position evaluation."""

from random import Random

from candidate import run


BIG = 1 << 215


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, ks, payload):
    for k in ks:
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
        assert actual == expected, (k, len(expected))


def watch(x, read):
    if x % 7 == 0:
        return -x
    field = "right" if read("switch") else "left"
    value = read(field)
    return value - x if value < x else x + read(field) + read("extra")


def project(raw):
    return raw // 3 if raw % 4 else -BIG


def small():
    assert run(int, int, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert run(int, int, 0, ((), ())) == ()
    assert run(int, int, 0, ((), (((), ()),))) == ((),)
    compare(int, project, (0, 1), ((), (((), (-BIG,)), ((), (BIG,)))))
    compare(int, int, (0, 1, 4, 8), ((), (((), (-8, 5, 5, 7, -8, 7, 5, -9)),)))
    repeated = (BIG,) * 200
    compare(int, project, (0, 1, 200), ((), (((), repeated), ((), repeated))))
    initial = (("switch", 0), ("left", 5), ("right", 5), ("extra", 1))
    compare(watch, int, (0,), (initial, (((), ()), ((("switch", 1),), (2,)), ((), ()))))
    items = (1, 1, -2, 2, 8, 7, -1, BIG) * 24
    changes = ((), (("switch", 1),), (("left", -BIG),), (("right", 8),),
               (("right", 8),), (("right", 4), ("switch", 0)), ())
    payload = initial, tuple((edit, items) for edit in changes)
    compare(watch, project, (0, 1, 11, len(items)), payload)


def misleading_samples():
    # Repeats appear only at sampled positions, then only between them.
    many = tuple(-3 if i % 20 == 0 else BIG + i for i in range(480))
    few = tuple(i if i % 20 == 0 else -3 for i in range(480))
    fresh = tuple(range(480))
    altered = fresh[:7] + (BIG, -BIG) + fresh[9:]
    frames = tuple(((), xs) for xs in (many, few, fresh, altered, many[::-1], few[::-1]))
    compare(int, int, (0, 1, 29, 480), ((), frames))
    # Distinct keys can still converge at the second stage.
    compare(lambda x: x % 7, project, (0, 5), ((), frames))

    # The post lookup can retain an absent highest band. Only one member
    # of the next band remains, so selection has to cross another tie.
    full = tuple(range(192))
    sparse = tuple(x if x % 8 < 6 or x == 6 else 0 for x in full)
    frames = (((), full), ((), sparse), ((), sparse[::-1]), ((), full))
    compare(lambda x: x % 8, lambda y: (y - 3) * BIG, (0, 1, 24, 25), ((), frames))


def random_jobs():
    initial = (("switch", 1), ("left", -12), ("right", BIG), ("extra", 4))
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((int, ()), (watch, initial)):
            pool = (-BIG, BIG, BIG + 1, -3, -2, -1, 0, 1, 9, 34)
            frames = []
            for turn in range(24):
                n = rng.choice((17, 52, 127, 128, 129, 210, 381))
                if turn % 4 == 0:
                    items = tuple(rng.choice(pool) for _ in range(n))
                elif turn % 4 == 1:
                    items = items[::-1]
                elif turn % 4 == 2:
                    items = tuple(rng.randrange(-10000, 10000) for _ in range(n))
                else:
                    items = items[:-1] + (rng.choice(pool),)
                if fields and turn % 3 == 0:
                    edits = tuple((name, rng.choice(pool)) for name, _ in fields)
                elif fields and turn % 3 == 1:
                    edits = (("switch", rng.randrange(2)),)
                else:
                    edits = ()
                frames.append((edits, items))
            compare(score, project, (0, 1, 7), (fields, tuple(frames)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O for assertions.")
    small()
    misleading_samples()
    random_jobs()
