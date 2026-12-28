"""Differential checks against independent position-by-position evaluation."""

from random import Random

from candidate import run


def _reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)

    def read(name):
        return state[name]

    answers = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        values = []
        for item in items:
            raw = score(item, read) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(values)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def _check(score, post, payload, ks):
    for k in ks:
        expected = _reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple and got == expected, (k, got, expected)
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in got)


def _identity(x):
    return x


def _plain(x):
    return 17 * x - x % 11


def _watch(x, read):
    if x == 0:
        return -1
    if (x + read("route")) % 2:
        return x * read("left") - read("route")
    return read("right") - x + read("right")


def _band(x):
    return (x // 7) % 11 - 6


def _fixed():
    fields = (("route", 0), ("left", -4), ("right", 12))
    huge = 1 << 1400
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    _check(_plain, _band, ((), ()), (0, 1))
    _check(_watch, _identity, (fields, ()), (0, 2))
    _check(_plain, _identity, ((), (((), ()),)), (0,))
    _check(_watch, _identity, (fields, (((), ()), ((("left", 5),), ()),
                                      ((), (1,)), ((), ()))), (0,))
    for batch in ((-huge,), (7,) * 25, (-huge, 0, huge, 0, -huge, huge)):
        _check(_plain, _identity, ((), (((), batch),)), (0, 1, len(batch)))
        _check(_watch, _band, (fields, (((), batch),)), (0, 1, len(batch)))

    # A switch can redirect reads even if some outputs agree at the switch.
    items = (-1, 2, 0, 1, 2, -huge, 3, huge) * 24
    frames = (((), items), ((), items[::-1]), ((), items),
              ((("route", 1),), items), ((("left", huge),), items),
              ((("right", -huge), ("route", -1)), items),
              ((("right", -huge),), items), ((), tuple(list(items))))
    _check(_watch, _identity, (fields, frames), (0, 1, 4, 32, len(items)))
    _check(_watch, _band, (fields, frames), (0, 1, 9, len(items)))

    # A misleading sample, a nearly full table, a high tail and a new frame
    # whose highest band excludes an older, cached winner.
    prefix = (0, 1) * 8
    large = prefix + tuple(range(2, 4082))
    other = prefix + tuple(range(-400, 0))
    boundary = prefix + tuple(range(4081))
    ties = (6, 5, 5, 6, 1, 1, 2, 4) * 40
    frames = tuple(((), row) for row in (large, other, boundary, ties, ties[::-1]))
    _check(_identity, _identity, ((), frames), (0, 1, 8, 31, 75))
    _check(_identity, abs, ((), (((), (3, -3, 1, -1) * 32),)), (0, 1, 8, 128))
    _check(_identity, _band, ((), (((), tuple(range(64)) * 2),)), (0, 1, 14))


def _random_jobs():
    rng = Random(312772)
    lengths = (1, 2, 5, 17, 48, 63, 64, 65, 130, 256)
    for initial, score in (((), _plain),
                           ((("route", -1), ("left", 0), ("right", -1)), _watch)):
        for _ in range(36):
            frames = []
            for _ in range(rng.randint(1, 8)):
                changes = tuple((key, rng.randint(-11, 11)) for key, _ in initial
                                if rng.randrange(5) == 0)
                if frames and rng.randrange(4) == 0:
                    items = tuple(list(frames[-1][1]))
                else:
                    n = rng.choice(lengths)
                    limit = rng.choice((0, 1, 4, 64, 1 << 99))
                    items = tuple(rng.randint(-limit, limit) for _ in range(n))
                frames.append((changes, items))
            smallest = min(len(items) for _, items in frames)
            _check(score, rng.choice((_band, _identity, abs)), (initial, tuple(frames)),
                   (0, 1, rng.randint(1, smallest), smallest))


if __name__ == "__main__":
    _fixed()
    _random_jobs()
    print("Fixed cases and 72 seeded jobs passed.")
