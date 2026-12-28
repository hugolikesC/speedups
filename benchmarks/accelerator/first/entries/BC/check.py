"""Differential tests with independent full evaluation and explicit tie breaks."""

from random import Random

import candidate


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload):
    before = repr(payload)
    expected = direct(score, post, k, payload)
    actual = candidate.run(score, post, k, payload)
    assert repr(payload) == before
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (payload, k, actual, expected)
    return actual


def same(x):
    return x


def choose(x, read):
    if x < 0:
        return x
    name = "south" if read("side") else "north"
    return x + read(name) + read(name)


def half(value):
    return value // 2


def hand():
    assert compare(same, same, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert compare(same, same, 0, ((), ())) == ()
    assert compare(same, same, 0, ((), (((), ()),))) == ((),)
    initial = (("side", 0), ("north", 1), ("south", 2))
    assert compare(choose, half, 1, (initial, ())) == ()
    assert compare(choose, half, 1, (initial, (((), (7,)),))) == ((0,),)
    items = (1, 3, -1, 1)
    frames = (
        ((("north", 2),), items),
        ((("side", 1),), items),  # New dependency, equal answer.
        ((("north", 50),), items),
        ((("south", -3),), items),
        ((("side", 1), ("south", -3)), items),
    )
    assert compare(choose, half, 0, (initial, frames)) == (
        ((2, 3, -1, 2),) * 3 + ((-3, -2, -1, -3),) * 2
    )
    assert compare(choose, half, 2, (initial, frames)) == ((1, 0),) * 3 + ((2, 1),) * 2
    compare(choose, half, 0, (initial, frames + (
        ((("side", 0),), ()), ((), items), ((("north", 3),), items),
    )))
    large = 1 << 230
    for row in ((-large, 3, large, 5), (large, -large, 3, 3) * 6):
        fixed = (((("north", large),), row),) + (((), row),) * 4
        for k in (0, 1, len(row)):
            compare(choose, same, k, (initial, fixed))
            compare(same, half, k, ((), (((), row),) * 4))
            compare(choose, same, k, (initial, fixed[:1]))


def plain(x):
    return x * x - 7


def watched(x, read):
    if not x % 5:
        return x
    name = ("a", "b", "c")[(x + read("route")) % 3]
    v = read(name)
    if v < 0:
        return x + read("base") - read(name) + read("fee")
    return x * read(name) + v + read("base")


def folded(raw):
    return (raw % 19) // 3 - 3


def random_cases():
    rng = Random(413)
    fields = (("a", 3), ("b", -1), ("c", 2), ("route", 0),
              ("base", -7), ("fee", -9), ("unused", 8))
    names = [name for name, _ in fields if name != "base"]
    domain = (-(1 << 150), -11, -3, -1, 0, 0, 1, 2, 5, 7, 8, 13, (1 << 170) + 1)
    for job in range(96):
        score, initial = (watched, fields) if job % 3 else (plain, ())
        state = dict(initial)
        frames = []
        minimum = rng.choice((0, 1, 3, 7))
        for i in range(rng.randint(1, 12)):
            changes = ()
            if initial and (not i or job % 5):
                edited = rng.sample(names, rng.choice((0, 1, 1, 2, len(names))))
                changes = tuple((s, rng.choice(domain) if i % 4 else state[s]) for s in edited)
                state.update(changes)
            size = rng.randint(minimum, 26)
            if i and rng.randrange(3) == 0:
                items = frames[-1][1]
            elif job % 4 == 0:
                items = tuple(rng.randrange(-500, 500) for _ in range(size))
            else:
                items = tuple(rng.choice(domain) for _ in range(size))
            frames.append((changes, items))
        payload = initial, tuple(frames)
        shortest = min(len(items) for _, items in frames)
        for k in (0, min(shortest, 1), shortest):
            compare(score, folded if job % 2 else half, k, payload)


if __name__ == "__main__":
    hand()
    random_cases()
    print("Hand checks and 96 seeded jobs passed")
