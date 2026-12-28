"""Differential checks against direct evaluation and a full positional sort."""

from random import Random

from candidate import run


BIG = (1 << 210) + 31
FIELDS = (("route", 0), ("west", -7), ("east", 5), ("extra", 2), ("unused", 8))


def identity(x):
    return x


def watched(x, read):
    if x % 7 == 0:
        return -x
    key = "east" if read("route") & 1 else "west"
    v = read(key)
    if v < 0:
        return read("extra") * x + read(key)
    return x - v


def band(x):
    return (x * x + 4 * x) % 9 - 5


def oracle(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for edits, items in frames:
        state.update(edits)
        points = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            points.append(post(raw))
        if k:
            order = sorted(range(len(points)), key=lambda i: (-points[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(points))
    return tuple(result)


def check(score, post, k, payload):
    expected = oracle(score, post, k, payload)
    got = run(score, post, k, payload)
    assert type(got) is tuple and all(type(row) is tuple for row in got)
    assert all(type(i) is int for row in got for i in row)
    assert got == expected, (k, payload, got, expected)
    return got


def fixed():
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), identity), (FIELDS, watched)):
        check(score, identity, 0, (initial, ()))
        check(score, identity, 0, (initial, (((), ()),)))
        for xs in ((-BIG,), (-3,) * 80, tuple(range(-33, 80)), (BIG, -BIG, 1) * 31):
            for k in (0, 1, len(xs)):
                check(score, identity, k, (initial, (((), xs),)))
    # Minima at every sampled position, all ties, and a sparse upper tail.
    rows = (
        tuple(-BIG if i % 8 == 0 else i % 11 for i in range(128)),
        (-9,) * 128,
        (-9,) * 124 + (BIG, 0, BIG, 0),
        tuple(-BIG if i % 4 == 0 else i * 41 % 17 for i in range(128)),
        tuple(-BIG if i % 4 == 0 else -i for i in range(128)),
    )
    for k in (0, 1, 2, 3, 8, 16, 17, 128):
        check(identity, identity, k, ((), tuple(((), row) for row in rows)))
        for row in rows:
            check(identity, identity, k, ((), (((), row),)))
    hot = (0, -2, 3, 7, 1, -2, BIG, -BIG) * 12
    burst = tuple(range(29, 125))
    frames = (
        ((), hot),
        ((("east", 18),), tuple(list(hot))),
        ((("route", 1), ("extra", BIG)), burst),
        ((("east", -2), ("west", 1)), hot),
        ((("route", 0),), burst[::-1]),
        ((("extra", 2),), hot),
        ((("west", -7), ("unused", -4)), hot),
        ((("route", 2),), hot),
        ((("route", 1), ("east", 5)), hot),
        ((("route", 0),), hot),
    )
    for post in (identity, band):
        for k in (0, 1, 4, 16, 96):
            check(watched, post, k, (FIELDS, frames))
    check(watched, identity, 0, (FIELDS, frames[:2] + (
        ((("route", 1),), ()), ((), hot), ((("route", 0),), ()), ((), hot))))
    # Changing a branch can preserve every score while changing future reads.
    same = (("route", 0), ("west", 5), ("east", 5), ("extra", 1))
    edits = ((), (), (("route", 1),), (("east", -1),), (("extra", 9),))
    for k in (0, 4):
        check(watched, identity, k, (same, tuple((change, hot) for change in edits)))


def varied(seed):
    rng = Random(seed)
    pool = (-BIG, -15, -7, -2, 0, 1, 3, 6, BIG)
    for initial, score in (((), identity), (FIELDS, watched)):
        for _ in range(40):
            count = rng.choice((1, 2, 6, 12))
            size = rng.choice((1, 9, 47, 48, 64, 149, 200))
            rows = []
            for _ in range(count):
                edits = tuple((name, rng.choice(pool)) for name, _ in initial
                              if rng.randrange(4) == 0)
                if rows and rng.randrange(3) == 0:
                    xs = rng.choice(rows)[1]
                else:
                    n = size + rng.randrange(4)
                    if rng.randrange(2):
                        xs = tuple(rng.choices(pool, k=n))
                    else:
                        xs = tuple(rng.randrange(-500, 501) for _ in range(n))
                rows.append((edits, xs))
            payload = (initial, tuple(rows))
            for k in (0, 1, min(4, size), rng.randint(1, size)):
                check(score, rng.choice((identity, band)), k, payload)


if __name__ == "__main__":
    fixed()
    varied(1)
    varied(2)
    print("All differential checks passed.")
