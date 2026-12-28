"""Independent per-position and full-sort oracle for short jobs."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        if initial:
            grades = tuple(post(score(x, lambda name: state[name])) for x in items)
        else:
            grades = tuple(post(score(x)) for x in items)
        if k:
            order = sorted(range(len(items)), key=lambda i: (-grades[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(grades)
    return tuple(replies)


def compare(score, post, k, payload):
    initial, frames = payload
    before = (tuple((name, v) for name, v in initial),
              tuple((tuple((name, v) for name, v in changes), tuple(x for x in items))
                    for changes, items in frames))
    expected = reference(score, post, k, before)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert actual == expected, (k, actual, expected)
    assert payload == before
    return actual


def identity(x):
    return x


def branch(x, read):
    if x < 0:
        return x
    name = "left" if read(name="gate") == 0 else "right"
    return x + read(name) + read(name)


def hand():
    initial = (("gate", 0), ("left", 3), ("right", -4))
    for score, start in ((identity, ()), (branch, initial)):
        for k in (0, 1, 3):
            assert compare(score, identity, k, (start, ())) == ()
        assert compare(score, identity, 0, (start, (((), ()),))) == ((),)
        assert compare(score, identity, 1, (start, (((), (-7,)),))) == ((0,),)
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    data = (1, 0, 1, -1, 2)
    changes = (("gate", 1), ("right", -4))
    half = lambda x: x // 2
    assert compare(branch, half, 3, (initial, ((changes, data),))) == ((3, 4, 0),)
    frames = (((), data), (changes, ()), ((), data), ((("left", 17),), data),
              ((("right", 4),), data), ((("gate", 0),), data))
    assert compare(branch, half, 0, (initial, frames)) == (
        (3, 3, 3, -1, 4), (), (-4, -4, -4, -1, -3),
        (-4, -4, -4, -1, -3), (4, 4, 4, -1, 5), (17, 17, 17, -1, 18))


def layouts():
    # The same distinct keys and grades can correspond to different winners.
    a = (0, 7, -7, 7, 0, -7, 0, 7) * 4
    b = (0, 0, 7, 0, -7, -7, 7, 7) * 4
    for k in (0, 1, 2, 5, 13, 32):
        views = (a, a, b, b[::-1], (10,) * 32, tuple(range(32)))
        payload = ((), tuple(((), xs) for xs in views))
        compare(identity, identity, k, payload)
        compare(abs, identity, k, payload)
        compare(identity, abs, k, payload)
        compare(identity, lambda x: -12, k, payload)
    # A shared first key, full and partial overlap, then sustained replacement.
    warm = tuple(range(48))
    views = (warm, warm[1:] + warm[:1], warm[:47] + (199,), warm * 3)
    views += tuple((0,) + tuple(range(start, start + 47)) for start in range(80, 500, 47))
    for k in (0, 4):
        payload = ((), tuple(((), xs) for xs in views))
        compare(identity, lambda x: x % 11, k, payload)
        compare(lambda x: x % 19, lambda x: x * x, k, payload)
        compare(lambda x: x % 3, identity, k, payload)
    huge = 1 << 600
    rare = tuple(range(40)) + (-huge,) * 6 + tuple(range(40, 120)) + (huge, -1, -2)
    compare(identity, abs, 4, ((), (((), rare),)))
    # Middle duplicates need not appear in the packer's fixed sample.
    hidden = tuple(range(30)) + (500,) * 30 + tuple(range(60, 140))
    compare(identity, identity, 10, ((), (((), hidden),)))


def watched(x, read):
    if x % 5 == 0:
        return x
    selector = (x + read("gate")) % 2
    level = read("left" if selector else "right")
    if level < read("offset"):
        return x % 9 + level - read("offset")
    return x * level + read("gate")


def random_jobs():
    big = 1 << 171
    names = ("gate", "left", "right", "offset")
    for seed in (1, 2, 17, 19):
        rng = Random(seed)
        for k in (0, 1, 2, 7, 16):
            state = dict(zip(names, (0, -big, big, 0)))
            initial = tuple(state.items())
            frames = []
            for j in range(24):
                n = max(k, rng.choice((0, 1, 7, 8, 9, 25, 64, 95, 96, 97, 161)))
                if j % 6 == 1:
                    items = frames[-1][1]
                elif j % 6 == 2:
                    items = frames[-1][1][::-1]
                elif j % 6 == 3:
                    items = tuple(range(-(n // 2), n - n // 2))
                else:
                    pool = (-big, -2, -1, 0, 1, big) + tuple(
                        rng.randrange(-39, 40) for _ in range(rng.randrange(28)))
                    items = tuple(rng.choice(pool) for _ in range(n))
                if j % 8 == 2:
                    changes = tuple(state.items())
                else:
                    edits = rng.sample(names, rng.choice((0, 0, 1, 2, 4)))
                    changes = tuple((name, rng.choice((-big, -2, 0, 1, 8, big))) for name in edits)
                state.update(changes)
                frames.append((changes, items))
            post = lambda x: x // 2 if x < 0 else x % 13
            compare(watched, post, k, (initial, tuple(frames)))
            compare(lambda x: x % 17, post, k, ((), tuple(((), xs) for _, xs in frames)))


if __name__ == "__main__":
    hand()
    layouts()
    random_jobs()
