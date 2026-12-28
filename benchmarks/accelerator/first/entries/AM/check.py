"""Independent per-position oracle and small differential tests."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for edits, items in frames:
        state.update(edits)
        row = []
        for x in items:
            value = score(x, state.__getitem__) if initial else score(x)
            row.append(post(value))
        if k:
            row = sorted(range(len(row)), key=lambda i: (-row[i], i))[:k]
        replies.append(tuple(row))
    return tuple(replies)


def compare(score, post, payload, counts):
    for k in counts:
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
        assert actual == expected, (k, payload, expected, actual)


def identity(x):
    return x


def convert(x):
    return x % 11 - 5 if x & 1 else x // 4


def route(x, read):
    if x < 0:
        return x
    if x % 2 == 0:
        return x + read("base")
    side = "right" if read("switch") & 1 else "left"
    return x + read(side) + read(side)


def examples():
    big = 1 << 180
    initial = (("switch", 0), ("left", 7), ("right", 7), ("base", -1), ("idle", 9))
    for state, score in (((), identity), (initial, route)):
        compare(score, identity, (state, ()), (0, 1))
        compare(score, identity, (state, (((), ()),)), (0,))
        compare(score, identity, (state, (((), (-big,)),)), (0, 1))
        compare(score, identity, (state, (((), (3,) * 12),)), (0, 1, 5, 12))
    row = (4, 7, 4)
    assert run(identity, identity, 2, ((), (((), row),))) == ((1, 0),)
    jobs = (row, row[::-1], (7, 7, 4), (4, 4, 7), (-big, 4, big), row)
    compare(identity, identity, ((), tuple(((), r) for r in jobs)), (0, 1, 2, 3))
    mixed = (1, 2, 1, 3, -big, 4, 3)
    frames = (
        ((("base", 0),), mixed),
        ((("idle", 10),), mixed),
        ((("switch", 1),), mixed),  # The new read returns the old value.
        ((("right", -big),), mixed),
        ((("left", big),), mixed),
        ((("idle", 11),), mixed),
        ((("right", 0), ("base", -9)), mixed[::-1]),
        ((("base", 5),), (2, -1, 2, 4)),
        ((("base", 0), ("right", -big)), mixed),
        ((("switch", 0),), mixed),
        ((("switch", 0),), mixed),
    )
    compare(route, identity, (initial, frames), (0, 1, 3, 4))
    compare(route, convert, (initial, frames), (0, 1, 3))
    empty_edits = (((), ()), ((("left", 0),), ()), ((), mixed), ((), ()))
    compare(route, identity, (initial, frames + empty_edits), (0,))
    all_even = (0, 2, 4, 4, 6)
    sweep = tuple(((("base", x),), all_even) for x in (0, 1, 2, 0, -4, 2, -big))
    compare(route, convert, (initial, sweep), (0, 1, 5))


def burst_check():
    # Test-only call log. The score depends only on its two inputs.
    calls = []

    def offset(x, read):
        calls.append(x)
        return x + read("offset")

    a = (8, 8, 4, 6, 4)
    frames = (
        ((), a), ((), a),
        ((("offset", 1),), (9, 9, 9)),
        ((("offset", 2),), (3, 3, 3)),
        ((("offset", 0),), a),
        ((), (6, 7, 4, 8)),
    )
    payload = ((("offset", 0),), frames)
    expected = direct(lambda x, read: x + read("offset"), identity, 2, payload)
    assert run(offset, identity, 2, payload) == expected
    assert calls == [8, 4, 6, 9, 3, 7]


def generated(seed):
    rng = Random(seed)
    names = ("switch", "left", "right", "base", "idle")
    pool = (-5, -1, 0, 1, 2, 3, 6, 9, 15, 1 << 137, -(1 << 139))
    for _ in range(40):
        initial = tuple((name, rng.choice(pool)) for name in names)
        minimum = rng.randrange(5)
        batches = [tuple(rng.choices(pool, k=rng.randint(minimum, 20))) for _ in range(4)]
        frames = []
        for _ in range(rng.randint(1, 18)):
            edits = tuple((name, rng.choice(pool))
                          for name in rng.sample(names, rng.choice((0, 0, 1, 1, 2, 5))))
            if rng.randrange(4):
                items = rng.choice(batches)
            else:
                items = tuple(rng.choices(pool, k=rng.randint(minimum, 16)))
            frames.append((edits, items))
        shortest = min(len(items) for _, items in frames)
        counts = (0, 1, rng.randint(1, shortest), shortest) if shortest else (0,)
        compare(route, convert, (initial, tuple(frames)), counts)
        plain = ((), tuple(((), items) for _, items in frames))
        compare(lambda x: x * x - 7, convert, plain, counts)


if __name__ == "__main__":
    examples()
    burst_check()
    generated(1)
    generated(2)
    print("Passed directed examples, burst call log and seeded differential tests.")
