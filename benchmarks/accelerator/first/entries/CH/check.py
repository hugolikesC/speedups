"""Fresh position-by-position reference with explicit tie breaking."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            fields[name] = value
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            pairs = sorted((-value, i) for i, value in enumerate(values))
            replies.append(tuple(i for _, i in pairs[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, k, payload, expected=None):
    reference = direct(score, post, k, payload)
    if expected is not None:
        assert reference == expected
    answer = run(score, post, k, payload)
    assert type(answer) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in answer)
    assert answer == reference, (k, payload, answer, reference)


def identity(x):
    return x


def routed(x, read):
    if x == 0:
        return 0
    name = "left" if read("mode") == 0 else "right"
    return x * read(name) + read(name)


def grouped(x, read):
    if x % 5 == 0:
        return x % 7
    if read("mode") == 0:
        return (read("left") * x + read("left")) % 17
    if read("right") < 0:
        return x - read("left")
    return x % 9 + read("right")


def examples():
    check(identity, abs, 0, ((), ()), ())
    check(identity, abs, 0, ((), (((), ()),)), ((),))
    check(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    check(identity, abs, 0, ((), (((), (-5,)),)), ((5,),))
    check(identity, abs, 1, ((), (((), (-5,)),)), ((0,),))
    check(identity, abs, 3, ((), (((), (6,) * 9),)), ((0, 1, 2),))
    check(abs, identity, 0, ((), (((), (7, -7)), ((), ()), ((), (-7,)))), ((7, 7), (), (7,)))
    fields = (("mode", 0), ("left", 2), ("right", 2))
    check(routed, abs, 4, (fields, ()), ())
    check(routed, abs, 0, (fields, (((("left", -4),), (2, 2)),)), ((12, 12),))
    items = (1, 2, -1, 0)
    frames = (((), items), ((("mode", 1),), items), ((("right", -5),), items),
              ((("left", 9),), items), ((("right", -5), ("mode", 0)), items))
    check(routed, identity, 0, (fields, frames),
          ((4, 6, 0, 0), (4, 6, 0, 0), (-10, -15, 0, 0), (-10, -15, 0, 0), (18, 27, 0, 0)))
    check(routed, abs, 2, (fields, frames))
    check(routed, abs, 0, (fields, (((("left", 7),), ()), ((), (1,)))), ((), (14,)))

    # One frame has enough global leaders, one has too few, one has none.
    rows = ((1, 2, 1, 3, 2, 3), (2, 0, 0, 1, 0, 2), (2, 0, 2, 0, 2, 2))
    job = ((), tuple(((), row) for row in rows + rows[-1:]))
    check(identity, lambda x: 10 if x % 2 else -x, 2, job,
          ((0, 2), (3, 1), (1, 3), (1, 3)))
    check(identity, lambda x: -11, 4, job, ((0, 1, 2, 3),) * 4)
    check(abs, identity, 2, ((), (((), (-4, 4)), ((), (0, 8)))), ((0, 1), (1, 0)))
    huge = 2**2048 + 123
    row = (huge, -huge, -2, -1, 0) + tuple(range(100, 160))
    for k in (0, 1, 3, len(row)):
        check(identity, lambda x: -(x * x), k, ((), (((), row),)))
        check(routed, lambda x: x % 7, k, (fields, (((), row),)))


def randomized():
    for seed in (1, 2, 73):
        rng = Random(seed)
        pool = tuple(range(-7, 8)) + (2**250, -(2**191))
        for trial in range(45):
            k = rng.choice((0, 0, 1, 2, 5, 13))
            state = {"mode": 0, "left": 2, "right": -2} if trial % 2 else {}
            initial = tuple(state.items())
            frames = []
            for _ in range(rng.randrange(1, 9)):
                edits = []
                for name in rng.sample(tuple(state), rng.randrange(1 + len(state))):
                    new = rng.choice((0, 1, state[name], rng.choice(pool)))
                    state[name] = new
                    edits.append((name, new))
                n = rng.randint(k, 55)
                case = rng.randrange(5)
                if case == 0:
                    items = (rng.choice(pool),) * n
                elif case == 1 and frames:
                    items = frames[-1][1][::-1]
                elif case == 2:
                    items = tuple(rng.sample(range(-300, 300), n))
                else:
                    items = tuple(rng.choices(pool, k=n))
                frames.append((tuple(edits), items))
            score = grouped if initial else lambda x: (x * x - 2 * x) % 19
            post = rng.choice((abs, identity, lambda x: x % 3 - 1, lambda x: -(x**2)))
            check(score, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    randomized()
