"""Direct positional comparisons and checks of the post call set."""

from random import Random

from candidate import run


BIG = 1 << 241
INITIAL = (("switch", 0), ("left", BIG), ("right", -BIG), ("offset", 7))


def identity(x):
    return x


def watch(x, read):
    if x % 5 == 0:
        return x
    if x % 5 == 1:
        return x + read("offset") - read("offset")
    field = "right" if read("switch") & 1 else "left"
    v = read(field)
    return (x + v) % 7 if v < 0 else x * v + read("offset")


def fold(x):
    return -x if x % 4 == 0 else (x * x) % 11


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    needed = set()
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        raw = [score(x, state.__getitem__) if initial else score(x) for x in items]
        values = [post(value) for value in raw]
        if not k or len(set(raw)) > 1:
            needed.update(raw)
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies), needed


def compare(score, post, k, payload):
    before = repr(payload)
    expected, needed = direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert expected == actual, (payload, k, expected, actual)

    # Local test instrumentation records calls separately from the value check.
    calls = []

    def observed(x):
        calls.append(x)
        return post(x)

    assert run(score, observed, k, payload) == expected
    assert set(calls) == needed and len(calls) == len(needed)
    assert repr(payload) == before


def hands():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), identity), (INITIAL, watch)):
        for k in (0, 1):
            compare(score, fold, k, (initial, ()))
            compare(score, fold, k, (initial, (((), (-BIG,)),)))
            compare(score, fold, k, (initial, (((), (-1,)), ((), (1,)))))
        compare(score, fold, 0, (initial, (((), ()),)))
        compare(score, fold, 0, (initial, (((), ()), ((), ()))))
        for items in ((-2, -1), (1, -1), (2, 2), (7, 4, 4, 7), (BIG, 0, BIG, -BIG)):
            for k in range(len(items) + 1):
                compare(score, fold, k, (initial, (((), items),)))
    a = (2, 7, 2, 11, 0, -BIG)
    b = tuple(reversed(a))
    fixed = (((("left", 0),), a), ((), b), ((), a))
    edited = fixed + (
        ((("switch", 1),), b),
        ((("left", -1), ("right", -BIG)), b),
        ((("switch", 0), ("offset", 5)), a),
        ((("right", 2), ("switch", 1)), a),
    )
    for k in (0, 1, 3, 6):
        compare(watch, fold, k, (INITIAL, fixed))
        compare(watch, fold, k, (INITIAL, edited))
        compare(lambda x: x % 2, identity, k, ((), (((), a), ((), b))))
    compare(watch, fold, 0, (INITIAL, (((("switch", 1),), ()), ((), a),
                                        ((("right", 0),), ()), ((), a))))
    # Each constant row drops out of a ranking even if the next row differs.
    rows = (((), (3, 6, 9)), ((), (1, 4, 7)), ((), (1, 2, 2)))
    for k in (0, 1, 2, 3):
        compare(lambda x: x % 3, fold, k, ((), rows))
        compare(lambda x: x % 3, identity, k, ((), rows[:2]))
        compare(lambda x: 3, fold, k, ((), rows))
        compare(identity, lambda x: 0, k, ((), rows))
        compare(identity, fold, k, ((), (((), (1, 1, 1)),) * 2))
    varied = (((), (2, 8)), ((("offset", 0),), ()), ((), (9, 9, 9)))
    compare(lambda x, read: 3, fold, 0, (INITIAL, varied))


def random_cases():
    pool = (-BIG, BIG, BIG + 1, 1 - BIG, -2, -1, 0, 1, 2, 3, 4, 5, 8, 10, 12)
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), identity), ((), lambda x: x % 4), (INITIAL, watch)):
            for trial in range(60):
                minimum = rng.randrange(7)
                frames = []
                for j in range(rng.randint(1, 7)):
                    changes = ()
                    if initial and (trial % 3 or not j):
                        names = rng.sample(initial, rng.randint(0, len(initial)))
                        changes = tuple((name, rng.choice(pool)) for name, _ in names)
                    size = rng.randint(minimum, 22)
                    if j and rng.randrange(5) == 0:
                        items = frames[-1][1]
                    elif rng.randrange(4) == 0:
                        items = (rng.choice(pool),) * size
                    else:
                        items = tuple(rng.choice(pool) for _ in range(size))
                    frames.append((changes, items))
                payload = initial, tuple(frames)
                compare(score, fold, 0, payload)
                if minimum:
                    compare(score, fold, minimum, payload)


if __name__ == "__main__":
    hands()
    random_cases()
