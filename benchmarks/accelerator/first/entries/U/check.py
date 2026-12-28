"""Check full first-job replies against uncached independent evaluation."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            ids = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(ids[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload, ks):
    snapshot = repr(payload)
    for k in ks:
        expected = reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in result)
        assert result == expected, (k, expected, result)
        assert repr(payload) == snapshot


def identity(x):
    return x


def watched(x, read):
    if x % 7 == 0:
        return x
    name = "left" if (x + read("route")) % 2 else "right"
    level = read(name)
    if level < 0:
        return level + read("offset") + x % 5
    return level + read(name) - x % 3


def project(raw):
    if abs(raw) > 500:
        return -raw
    return raw % 11 - 6


def small():
    example = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, example) == ((1, 0),)
    compare(identity, identity, example, (0, 1, 2, 3))
    compare(identity, identity, ((), ()), (0, 5))
    compare(watched, project, ((("route", 1),), ()), (0, 1))
    compare(identity, project, ((), (((), ()), ((), ()), ((), (-3,)))), (0,))
    compare(identity, identity, ((), (((), (-2**200,)),)), (0, 1))

    initial = (("route", 0), ("left", 4), ("right", 4), ("offset", -3))
    hot = (-2, -1, 1, 2, 1, 4, 5, 0) * 13
    frames = (
        ((), hot),
        ((("route", 0),), hot),
        ((("route", 1),), hot),
        ((("route", 1), ("left", -5)), hot),
        ((("offset", 2**200),), hot),
        ((), hot[::-1]),
        ((), hot[::-1]),
        ((("right", -2**180), ("left", 7), ("route", 0)), hot),
        ((), hot[:20] + (13,) + hot[-20:]),
    )
    compare(watched, project, (initial, frames), (0, 1, 8, 41))
    empty_edit = (((("left", -3),), ()), ((), ()), ((), hot))
    compare(watched, project, (initial, frames[:1] + empty_edit), (0,))


def blocks():
    huge = 1 << 220
    tie = (-4,) * 64 + (9, -4, 9, 9, -5, -4) * 50
    ramp = tuple(range(-100, 420))
    peak = (-huge,) * 100 + (huge, -huge, huge) * 90
    compare(identity, identity, ((), (((), tie), ((), ramp), ((), peak))),
            (0, 1, 4, 16, 17, 33))
    compare(lambda x: x % 5, project, ((), (((), ramp), ((), ramp[::-1]))),
            (0, 1, 12, 520))

    # A repetitive prefix hides a long unique suffix in each full block.
    first = (0,) * 80 + tuple(range(1, 1969))
    second = (0,) * 80 + tuple(range(1969, 3937))
    long = first + second + (huge, huge, -huge, huge, -1)
    compare(identity, identity, ((), (((), long),)), (0, 1, 8, 2049, len(long)))
    compare(identity, project, ((), (((), first), ((), first + (0,)))), (0, 8))
    new_items = tuple(range(4104))
    compare(lambda x: -1 if x % 2048 < 80 else x, project,
            ((), (((), new_items),)), (0,))
    initial = (("left", 1), ("right", -1), ("route", 2), ("offset", -3))
    repeated = (1, 0, -1, 5, 2, 2, 1, 4) * 257
    compare(watched, project, (initial, (((), repeated), ((("route", 3),), repeated))),
            (0, 6))


def random_cases():
    initial = (("route", 0), ("left", -2), ("right", 4), ("offset", 7))
    big = 1 << 140
    for seed in (1, 2):
        rng = Random(seed)
        for setup, score in (((), identity), (initial, watched)):
            for _ in range(5):
                frames = []
                for f in range(5):
                    n = rng.choice((12, 31, 64, 127, 256, 315))
                    if f == 2:
                        items = frames[-1][1]
                    elif f % 2:
                        items = tuple(rng.randrange(-200, 200) for _ in range(n))
                    else:
                        items = tuple(rng.choice((-big, -7, -2, -1, 0, 1, 2, 3, big))
                                      for _ in range(n))
                    changes = tuple((name, rng.randrange(-8, 9)) for name, _ in setup
                                    if rng.randrange(3) == 0)
                    frames.append((changes, items))
                compare(score, project, (setup, tuple(frames)), (0, 1, rng.randint(2, 12)))


if __name__ == "__main__":
    small()
    blocks()
    random_cases()
