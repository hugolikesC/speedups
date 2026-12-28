"""Compare the first job with fresh evaluation and a complete position sort."""

from random import Random

from candidate import run


def identity(x):
    return x


def conditional(x, read):
    if x % 7 == 0:
        return x
    if (read("branch") + x) % 2:
        return x * read("gain") + read("left") + read("left")
    name = "left" if read("switch") < 0 else "right"
    return read(name) - x


def project(x):
    return -x if x % 11 == 0 else x % 9 - 4


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    rows = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            rows.append(tuple(order[:k]))
        else:
            rows.append(tuple(values))
    return tuple(rows)


def compare(score, post, k, payload):
    saved = repr(payload)
    expected = reference(score, post, k, payload)
    result = run(score, post, k, payload)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, row in zip(result, expected):
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == row, (k, actual[:8], row[:8])
    assert repr(payload) == saved
    return result


def examples():
    initial = (("branch", 0), ("switch", 0), ("left", 3), ("right", 9), ("gain", -1))
    compare(identity, project, 0, ((), ()))
    compare(conditional, project, 0, (initial, ()))
    for k in (0, 1):
        compare(identity, project, k, ((), (((), (-2**120,)),)))
        compare(conditional, project, k, (initial, (((), (-1,)),)))
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)

    # The branch changes on an empty batch. Reusing the old source then
    # gives the wrong result, even though the requested keys are identical.
    hot = (1, 2) * 64
    watched = (((), hot), ((("branch", 1),), ()), ((), tuple(list(hot))),
               ((("branch", 1),), hot), ((("switch", -1), ("left", 6)), hot))
    rows = compare(conditional, identity, 0, (initial, watched))
    assert rows == ((5, 7) * 64, (), (8, 4) * 64, (8, 4) * 64, (5, 10) * 64)

    # Change an unread field first, then reach it with a new source and
    # finally switch the original source to that branch.
    left = (1, 3, 5) * 30
    both = (2,) + left[1:]
    edits = (((), left), ((("right", -9),), left), ((), both),
             ((("branch", 1),), left), ((("left", 11), ("right", 4)), left))
    rows = compare(conditional, identity, 0, (initial, edits))
    assert rows[0] == rows[1] and rows[2][0] == -11
    assert rows[3][0] == -10 and rows[4][0] == 3
    compare(conditional, lambda x: x % 2, 4, (initial, edits))
    compare(conditional, identity, 0, (initial, (((("gain", 5),), (1,)),)))

    # A fresh set of sources can still share intermediate values.
    series = tuple(range(192))
    frames = (((), series), ((), series[::-1]), ((), series[1:] + (0,)),
              ((), hot), ((), hot[:-1] + (2**150,)), ((), (9,) * 129))
    for k in (0, 1, 3, 17):
        compare(lambda x: x % 5, project, k, ((), frames))

    huge = 1 << 157
    for n in (127, 128, 129, 257, 1024):
        order = tuple(range(-n, 0))
        cases = (order, order[::-1], (huge,) * n,
                 (4,) * (n // 2) + (5,) + (4,) * (n - n // 2 - 1),
                 tuple((i % 5 - 2) * huge for i in range(n)))
        for k in (0, 1, 2, n // 8, n // 8 + 1, n):
            compare(identity, identity, k, ((), tuple(((), xs) for xs in cases)))


def randomized():
    initial = (("branch", 0), ("switch", 0), ("left", 2), ("right", -3), ("gain", 1))
    names = tuple(dict(initial))
    pool = (-2**150, -11, -2, -1, 0, 1, 2, 7, 2**170)
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((identity, ()), (conditional, initial)):
            for k in (0, 1, 3, 12):
                for _ in range(5):
                    frames = []
                    for n in (0, 2, 11, 12, 48, 49, 129, 256, 17, 0):
                        edits = ()
                        if fields:
                            edits = tuple((f, rng.choice(pool))
                                          for f in rng.sample(names, rng.randrange(6)))
                        size = max(n, k)
                        if rng.randrange(3):
                            xs = tuple(rng.choice(pool) for _ in range(size))
                        else:
                            xs = tuple(rng.randrange(-1000, 1000) for _ in range(size))
                        frames.append((edits, xs))
                    compare(score, project, k, (fields, tuple(frames)))


if __name__ == "__main__":
    examples()
    randomized()
