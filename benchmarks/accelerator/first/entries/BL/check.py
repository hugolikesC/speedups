"""Differential checks for pure scalar stages and ordered results."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        if initial:
            values = [post(score(x, state.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple
        for row in result:
            assert type(row) is tuple and all(type(x) is int for x in row)
        assert result == expected, (k, result, expected)


def same(x):
    return x


def folded(x):
    return -abs(x % 11 - 5)


def watch(x, read):
    if x % 5 == 0:
        return x
    if (x + read("switch")) % 3:
        return x + read("east") + read("east")
    if read("west") < 0:
        return read("other") - x
    return read("west") * x


def hand():
    assert run(same, same, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    check(same, same, ((), ()), (0,))
    check(watch, same, ((("east", 1),), ()), (0,))
    check(same, same, ((), (((), ()),)), (0,))
    check(same, folded, ((), (((), (-2**450,)),)), (0, 1))

    def choose(x, read):
        return x + read("east" if read("switch") else "west")

    initial = (("switch", 0), ("east", 2), ("west", 2))
    rows = (
        ((), (-1,)),
        ((("switch", 1),), (-1,)),
        ((("east", 3),), ()),
        ((), (-1,)),
        ((("west", 7),), (-1,)),
        ((("switch", 0),), (-1,)),
    )
    assert run(choose, same, 0, (initial, rows)) == ((1,), (1,), (), (2,), (2,), (6,))
    check(choose, same, (initial, rows[:1]), (0, 1))
    check(choose, same, (initial, rows), (0,))


def targeted():
    huge = 1 << 400
    keys = tuple(range(-96, 96))
    new = tuple(x + 192 for x in keys)
    # Disjoint inputs can have the same intermediate values in another order.
    repeat = (((), keys), ((), new[::-1]), ((), tuple(x + 384 for x in keys)))
    check(lambda x: x % 192, folded, ((), repeat), (0, 1, 7))
    check(lambda x: x % 8, same, ((), repeat), (0, 2))
    mixed = (huge,) + keys[1:-1] + (-huge,)
    some = keys[:160] + new[:32]
    sparse = tuple(123456 if i in (2, 96) else i for i in range(192))
    constant = (huge,) * len(keys)
    rows = (keys, keys[::-1], new, some, mixed, keys, constant, sparse, sparse,
            tuple(range(16)), (0,) * 15, keys[:24] * 8, keys[72:] + keys[:72])
    payload = ((), tuple(((), row) for row in rows))
    for score in (same, lambda x: x % 9, lambda x: -abs(x), lambda x: -1):
        check(score, folded, payload, (0, 1, 3, 15))

    # The ranking shortcut sees many maximum ties or a unique maximum.
    ties = (0, 9, 9, -huge, 9) * 56
    check(same, same, ((), (((), ties), ((), ties[::-1]))), (0, 1, 32, 33, len(ties)))
    # Cross the indexing ceiling and force one cache to grow past it.
    big = tuple(range(4096))
    rows = (big, big[::-1], big[1:] + (huge,), big + (1,), big, big)
    check(same, folded, ((), tuple(((), row) for row in rows)), (0, 4))

    initial = (("switch", 1), ("east", -huge), ("west", 0), ("other", -4))
    edits = ((), (("east", -huge),), (("east", 2),), (("west", -2),),
             (("switch", 0), ("other", huge)), (("west", 4),), ())
    rows = tuple((edit, keys[:24] * 8) for edit in edits)
    check(watch, same, (initial, rows), (0, 1, 10, len(keys)))


def randomized():
    initial = (("switch", 0), ("east", 5), ("west", -1), ("other", 7))
    for seed in (1, 2):
        rng = Random(seed)
        for score, start in ((watch, initial), (same, ())):
            for _ in range(15):
                frames = []
                for i in range(12):
                    changes = tuple((name, rng.randint(-3, 4))
                                    for name, _ in start if rng.randrange(4) == 0)
                    if i and rng.randrange(4) == 0:
                        items = frames[-1][1]
                    else:
                        bound = rng.choice((1, 5, 200, 1 << 92))
                        items = tuple(rng.randint(-bound, bound)
                                      for _ in range(rng.randrange(5, 130)))
                    frames.append((changes, items))
                check(score, rng.choice((same, folded)), (start, tuple(frames)), (0, 1, 5))


if __name__ == "__main__":
    hand()
    targeted()
    randomized()
