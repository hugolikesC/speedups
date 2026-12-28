"""Differential tests against independent, per-position evaluation."""

from random import Random

import candidate


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for key, value in changes:
            fields[key] = value
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def verify(score, post, payload, ranks):
    untouched = repr(payload)
    for k in ranks:
        expected = direct(score, post, k, payload)
        got = candidate.run(score, post, k, payload)
        assert type(got) is tuple and len(got) == len(expected)
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in got)
        assert got == expected, (k, payload, got, expected)
        assert repr(payload) == untouched


def identity(x):
    return x


def plain(x):
    return x * (x % 9 - 4)


def post(x):
    return 10 - abs(x // 5)


def watched(x, read):
    if x % 7 == 0:
        return plain(x)
    route = read("switch")
    lane = str((x + route) % 3)
    bank = "a" if route & 1 else "b"
    value = read(bank + lane)
    if value < 0:
        value += read("offset")
    return plain(x) + value + read(bank + lane) - read("switch")


def hand():
    assert candidate.run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    huge = 1 << 200
    fields = (("switch", 0), ("left", 7), ("right", 7), ("unused", 0))

    def branch(x, read):
        if x < 0:
            return huge
        return x + read("right" if read("switch") else "left")

    for score, setup in ((plain, ()), (branch, fields)):
        verify(score, post, (setup, ()), (0, 1))
        verify(score, post, (setup, (((), ()),)), (0,))
        verify(score, post, (setup, (((), (-huge,)),)), (0, 1))
        verify(score, post, (setup, (((), (huge, -huge, 1) * 10),)), (0, 1, 3, 30))

    verify(branch, identity, (fields, (((("left", -1),), (0, 1, 2)),)), (0, 2))

    # Tag collisions, a repeated batch, and the same request in two
    # alternating field states. The first branch switch preserves values.
    a = (4, 4, -1, 2) * 20
    b = a[:5] + (0,) + a[6:]
    c = tuple(range(121))
    frames = (
        ((), a), ((("unused", 1),), tuple(list(a))), ((("switch", 1),), a),
        ((("left", huge),), a), ((("right", -huge),), a), ((("right", 7),), a),
        ((("right", -huge),), a), ((), b), ((), a), ((), b), ((), c),
        ((("left", 7),), (0,) * 48), ((("right", 7),), a), ((), tuple(list(a))),
    )
    verify(branch, identity, (fields, frames), (0, 1, 7, 48))
    verify(branch, post, (fields, frames + (((("switch", 0),), ()), ((), a))), (0,))
    verify(plain, post, ((), tuple(((), items) for _, items in frames)), (0, 1, 9))
    # A burst reads other fields and then returns to a previous request.
    # The early change arrives with no items, but must still take effect.
    sparse = (((), a), ((("left", 13),), ()), ((), c), ((), a),
              ((("switch", 1),), c), ((("left", 20),), c),
              ((("switch", 0), ("left", 13)), a), ((), a))
    verify(branch, identity, (fields, sparse), (0,))

    # The first 32 distinct items seed a later overlapping item table.
    first = tuple(range(45))
    second = first[:40] + (48, 49, 40)
    third = first[:40] + (40, 48, 49)
    verify(branch, post, (fields, (((), first), ((), second), ((), third),
                                   ((("left", 11),), second), ((), first))),
           (0, 1, 13, 43))


def randomized():
    rng = Random(21)
    fields = tuple((bank + str(i), 0) for bank in "ab" for i in range(3))
    fields += (("offset", -10), ("unused", 0), ("switch", 0))
    huge = 1 << 176
    pool = tuple(range(-6, 7)) + (-huge, huge + 7)
    for score, initial in ((plain, ()), (watched, fields)):
        for case in range(48):
            minimum = rng.choice((1, 3, 16, 32))
            base = tuple(rng.choices(pool, k=rng.randint(minimum, 64)))
            items = base
            frames = []
            for step in range(rng.randint(1, 19)):
                kind = rng.randrange(6)
                if kind == 0:
                    items = base
                elif kind == 1:
                    items = items[::-1]
                elif kind == 2:
                    i = rng.randrange(len(items))
                    items = items[:i] + (rng.choice(pool),) + items[i + 1:]
                elif kind == 3:
                    items = tuple(rng.choices(pool, k=rng.randint(minimum, 75)))
                elif kind == 4:
                    items = tuple(range(rng.randint(minimum, 75)))
                edits = ()
                if initial and rng.randrange(3):
                    size = rng.choice((1, 2, len(initial)))
                    edits = tuple((name, rng.choice(pool))
                                  for name, _ in rng.sample(initial, size))
                frames.append((edits, items))
            verify(score, post, (initial, tuple(frames)), (0, 1, minimum))
            if case % 5 == 0:
                gaps = tuple((edits, () if i % 3 == 1 else row)
                             for i, (edits, row) in enumerate(frames))
                verify(score, post, (initial, gaps), (0,))


if __name__ == "__main__":
    hand()
    randomized()
