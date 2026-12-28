"""Differential checks against fresh positional evaluation and a full sort."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for edits, items in frames:
        state.update(edits)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def check(score, post, payload):
    n = min((len(items) for _, items in payload[1]), default=1)
    for k in sorted({0, min(1, n), n // 2, n}):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
        assert actual == expected, (k, payload, expected, actual)


def identity(x):
    return x


def band(x):
    return (x // 3) % 11 - 5


def routed(x, read):
    if x % 7 == 0:
        return x
    key = "a" if read("route") & 1 else "b"
    y = read(key) + read(key) + read(key)
    if x & 1:
        return read("odd") - y + read("route")
    return y + read("even") - read(key)


def direct_field(x, read):
    return read(str(x))


def examples():
    huge = 1 << 260
    state = (("route", 0), ("a", 3), ("b", 3), ("odd", -1), ("even", huge), ("idle", 4))
    check(identity, identity, ((), ()))
    check(routed, band, (state, ()))
    check(identity, identity, ((), (((), ()),)))
    check(routed, band, (state, (((("route", 1),), ()),)))
    check(identity, identity, ((), (((), (-huge,)),)))
    check(routed, identity, (state, (((("a", -huge), ("route", 1)), (1,)),)))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    items = (1, -1, 2, 7, 2, 0, huge, -huge, 1, 2)
    for row in (items, items * 5, tuple(range(-60, 60))):
        check(identity, band, ((), (((), row),)))
        check(routed, identity, (state, (((), row),)))
        check(identity, identity, ((), (((), row), ((), row), ((), row[::-1]))))

    # An equal-valued reroute must subscribe to the newly selected field.
    stream = (
        ((), items),
        ((("idle", 6),), items),
        ((("route", 1),), items),
        ((), items),
        ((("a", -huge),), items),
        ((("route", 1), ("b", 10)), items[::-1]),
        ((("a", huge), ("even", 0)), (0, 7, 7, 0)),
        ((("route", 0),), items),
        ((("b", 0),), items),
        ((), items),
    )
    check(routed, identity, (state, stream))
    check(routed, band, (state, stream[:2] + (((("b", 101),), ()),) + stream[2:]))

    # Strict losers, boundary ties, disappearing keys and full replacements.
    fields = (("1", 0), ("2", 5), ("3", 5), ("4", -7), ("5", 0))
    row = (1, 2, 3, 1, 4)
    frames = (
        ((), row), ((("4", -6),), row), ((("1", 5),), row),
        ((("2", 6),), row), ((("1", 6),), row), ((("3", 9),), row),
        ((("1", -1),), (3, 2, 3, 4)), ((("1", 9),), row),
        (fields, row), (fields, row), ((("1", -3), ("2", 0), ("4", 20)), row),
        ((), row), ((("1", 20),), row), ((), row[::-1]),
    )
    check(direct_field, identity, (fields, frames))
    assert run(direct_field, identity, 2, (fields, frames))[2] == (0, 1)


def randomized():
    names = ("route", "a", "b", "odd", "even", "idle")
    rng = Random(921)
    for trial in range(120):
        initial = tuple((name, rng.randrange(-3, 4)) for name in names)
        row = ()
        frames = []
        minimum = 0 if trial % 3 == 0 else 1
        for i in range(rng.randrange(1, 25)):
            if not i or rng.randrange(4) == 0:
                row = tuple(rng.randrange(-12, 13) for _ in range(rng.randrange(minimum, 36)))
            elif rng.randrange(8) == 0:
                row = row[::-1]
            count = rng.choice((0, 0, 1, 1, 2, 3, 6))
            changes = tuple((key, rng.randrange(-3, 4)) for key in rng.sample(names, count))
            frames.append((changes, row))
        check(routed, band if trial % 2 else identity, (initial, tuple(frames)))
        check(identity, band, ((), tuple(((), row) for _, row in frames)))


if __name__ == "__main__":
    examples()
    randomized()
    print("Passed explicit examples and 120 seeded jobs per mode")
