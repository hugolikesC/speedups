"""Differential checks for complete jobs with immutable integer replies."""

from random import Random

import candidate


def reference(score, post, k, payload):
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


def exercise(score, post, payload):
    initial, frames = payload
    original = repr(payload)
    limit = min((len(items) for _, items in frames), default=3)
    saved = []
    for k in sorted({0, min(1, limit), min(3, limit), limit}):
        expected = reference(score, post, k, payload)
        got = candidate.run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in got)
        saved.append((expected, got))
    assert repr((initial, frames)) == original
    for expected, got in saved:
        assert expected == got, (expected, got)


def identity(x):
    return x


def coarse(x):
    return (x // 7) % 5 - 2


def wide(x):
    return (x << 155) + (1 << 108)


def branch(x, read):
    if x < 0:
        return x
    if x == 0:
        return read("b" if read("route") else "a")
    return read("shared") * x + read("shared") - read("fixed")


def conditional(x, read):
    if x % 5 == 0:
        return x
    a = read("a" if (read("route") + x) % 2 else "b")
    if a > x:
        a -= read("shared")
    return a + read("route") - read("fixed")


FIELDS = (("route", 0), ("a", 8), ("b", 8), ("shared", 4), ("fixed", -1))


def examples():
    assert candidate.run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    exercise(identity, coarse, ((), ()))
    exercise(branch, wide, (FIELDS, ()))
    exercise(branch, wide, (FIELDS, (((("route", 1),), ()), ((), ()))))
    for size in (0, 1, 2, 15, 16, 17, 60):
        for items in ((-5,) * size, tuple(range(size)), tuple(i % 4 for i in range(size))):
            exercise(identity, identity, ((), (((), items),)))
            frame = ((("a", -22), ("shared", 1)), items)
            exercise(branch, wide, (FIELDS, (frame,) * 3))

    # The route changes while both alternatives still agree. A later change
    # to b must invalidate the single subscriber whose source key is zero.
    items = (0, 1, 2, -3, 0)
    frames = (
        ((), items), ((("route", 1),), items), ((("b", -30),), items),
        ((("a", -9),), items), ((("shared", 0), ("b", 19)), items),
        ((("route", 0),), items), ((("a", -9),), items),
        ((), items[::-1]), ((), (0, 0, 0)), ((("a", 30),), items),
    )
    exercise(branch, identity, (FIELDS, frames))
    exercise(branch, coarse, (FIELDS, frames + (((("route", 1),), ()), ((), items))))
    exercise(conditional, wide, (FIELDS, (((), (0,)), ((("a", 9),), (0,) * 4))))
    exercise(conditional, identity, (FIELDS, (
        ((("a", -1),), tuple(range(25))), ((("b", 9),), tuple(range(25, 50))),
        ((("route", 3),), tuple(range(50, 80))),
    )))
    huge = (2**300, -(2**250), -1, 3, 2**300, 0, -1)
    exercise(identity, wide, ((), (((), huge), ((), huge[::-1]), ((), huge))))
    exercise(branch, wide, (FIELDS, (
        ((("b", 2**333),), huge), ((("b", 2**333),), huge[::-1]), ((), (0,)),
    )))
    for distinct in (11, 12, 13):
        keys = tuple(i % distinct for i in range(16))
        exercise(identity, coarse, ((), (((), keys),)))


def randomized(seed):
    rng = Random(seed)
    for initial in ((), FIELDS):
        for _ in range(28):
            pool = (-2**174, 2**191, -9, -1, 0, 1, 3, 8, 20)
            frames = []
            items = ()
            for i in range(rng.randint(1, 9)):
                size = rng.randint(1, 24)
                mode = rng.randrange(5)
                if i == 0 or mode == 0:
                    items = tuple(rng.choice(pool) for _ in range(size))
                elif mode == 1:
                    items = tuple(rng.randint(-200, 200) for _ in range(size))
                elif mode == 2:
                    items = items[::-1]
                elif mode == 3:
                    items = (rng.choice(pool),) * size
                edits = tuple((name, rng.choice(pool)) for name, _ in initial
                              if rng.randrange(3) == 0)
                frames.append((edits, items))
            exercise(conditional if initial else wide, rng.choice((coarse, wide)),
                     (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    randomized(1)
    randomized(2)
