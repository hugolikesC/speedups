"""Differential checks for ordered results and ranked positions."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, payload, counts):
    for k in counts:
        want = direct(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in got)
        assert got == want, (k, len(got))


def same(x):
    return x


def watched(x, read):
    if x % 5 == 0:
        return x
    if (read("choice") + x) % 2:
        return x * read("left") + read("left")
    if read("right") < 0:
        return read("offset") - x
    return (x + 1) * read("right")


def band(x):
    return (x % 11) - 7


BIG = 1 << 380
FIELDS = (("choice", 0), ("left", 3), ("right", 3), ("offset", -BIG))


def fixed():
    assert run(same, same, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    check(same, same, ((), ()), (0, 1))
    check(watched, band, (FIELDS, ()), (0, 3))
    check(same, same, ((), (((), (-BIG,)),)), (0, 1))
    check(watched, same, (FIELDS, (((("choice", 1),), ()), ((), (1, -1)),
                                  ((("left", 0),), ()), ((), ()))), (0,))

    repeated = tuple(range(-4, 4)) * 25
    changes = ((), (("choice", 1),), (("right", -2),), (("offset", BIG),),
               (("right", -2),), (("left", -BIG), ("choice", 0)), ())
    check(watched, same, (FIELDS, tuple((c, repeated) for c in changes)),
          (0, 1, 7, len(repeated)))

    sparse = tuple(range(320))
    rotated = sparse[75:] + sparse[:75]
    frames = (sparse[:63], sparse[:64], sparse, rotated, rotated[::-1],
              (3,) * 340, tuple(range(31)) + (1,) + tuple(range(100, 205)),
              repeated[:32] + sparse, repeated, repeated[::-1],
              (-BIG, BIG, -2, -1, 0) * 39, sparse, sparse)
    plain = ((), tuple(((), keys) for keys in frames))
    check(same, same, plain, (0, 1, 3, 63))
    check(band, lambda x: x * x, plain, (0, 1, 9))
    check(same, lambda x: -BIG, plain, (0, 1, 12))

    # Grow a useful table beyond its retention limit, then finish directly.
    pairs = tuple(i // 2 for i in range(8500))
    check(same, band, ((), (((), pairs),)), (0,))


def randomized(seed):
    rng = Random(seed)
    pool = (-BIG, -BIG - 1, BIG + 1, -2, -1, 0, 1, 2, 6, 13)
    for initial, score in (((), same), (FIELDS, watched)):
        for job in range(24):
            frames = []
            previous = ()
            for step in range(7):
                edits = rng.sample(initial, rng.randrange(len(initial) + 1))
                changes = tuple((name, rng.choice(pool)) for name, _ in edits)
                length = rng.choice((1, 5, 31, 63, 64, 65, 95, 96, 161, 320))
                if step in (1, 3):
                    keys = previous if step == 1 else previous[::-1]
                elif step == 2:
                    keys = tuple(rng.sample(range(-800, 800), length))
                else:
                    keys = tuple(rng.choices(pool, k=length))
                frames.append((changes, keys))
                previous = keys
            shortest = min(len(keys) for _, keys in frames)
            check(score, band if job % 2 else same, (initial, tuple(frames)),
                  (0, 1, rng.randint(1, shortest)))


if __name__ == "__main__":
    fixed()
    randomized(1)
    randomized(2)
    print("All first-job checks passed.")
