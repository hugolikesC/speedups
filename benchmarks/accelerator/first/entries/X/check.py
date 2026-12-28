"""Differential checks and two deterministic callback counts."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(post(score(x)) for x in items)
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(values)
    return tuple(answers)


def check(score, post, k, payload):
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and actual == expected
    for page in actual:
        assert type(page) is tuple and all(type(x) is int for x in page)


def identity(x):
    return x


def plain(x):
    return 3 * x - 11


def watch(x, read):
    if x < 0:
        return x
    if x % 3 == 0:
        return x - read("fixed")
    if (x + read("gate")) % 2:
        return x + read("left") + read("left")
    return x - read("right")


def band(x):
    return max(-3, min(3, x // 4))


def edges():
    huge = 1 << 16000
    state = (("left", huge), ("right", 2), ("fixed", 1), ("gate", 0))
    for initial, score in (((), plain), (state, watch)):
        for k in (0, 1):
            check(score, identity, k, (initial, ()))
            check(score, identity, k, (initial, (((), (-huge,)),)))
        check(score, identity, 0, (initial, (((), ()), ((), ()), ((), (3,)), ((), ()))))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    check(watch, identity, 2, (state, (((("gate", 1),), (2, -2, 8)),)))
    # A branch change leaves old edges behind. Edit both old and new names.
    items = (1, 2, 0, -1, huge, 3, 5, 1, -huge, 0)
    frames = (
        ((), items),
        ((("gate", 1),), items),
        ((("left", 4),), items),
        ((("right", -huge),), items),
        ((("gate", 0), ("right", 3), ("fixed", huge)), items[::-1]),
        ((("gate", 0), ("left", -huge)), items),
        ((("fixed", 4),), items[1:]),
    )
    for k in (0, 1, 2, 5, 9):
        check(watch, identity, k, (state, frames))
        check(watch, band, k, (state, frames))
    # Partial and absent cached maxima, many ties and identical final values.
    batches = ((huge,) * 2 + (3, -2) * 15, (-2, 3) * 16, (4, 3) * 16,
               (40, 30) * 16, (31, 32) * 16, (huge,) * 32)
    payload = ((), tuple(((), batch) for batch in batches))
    for k in (0, 1, 2, 3, 8, 9, 32):
        check(identity, identity, k, payload)
        check(identity, band, k, payload)


def random_jobs():
    rng = Random(317)
    names = ("gate", "left", "right", "fixed", "unused")
    pool = tuple(range(-5, 13)) + (1 << 140, -(1 << 200))
    for _ in range(80):
        minimum = rng.randint(1, 15)
        frames = []
        items = (1,) * minimum
        for _ in range(rng.randint(1, 12)):
            changes = tuple((name, rng.randint(-9, 9))
                            for name in rng.sample(names, rng.randrange(6)))
            if rng.randrange(4):
                items = tuple(rng.choices(pool, k=rng.randint(minimum, 60)))
            frames.append((changes, items))
        initial = tuple((name, rng.randint(-9, 9)) for name in names)
        fixed = ((), tuple(((), xs) for _, xs in frames))
        changing = (initial, tuple(frames))
        for k in (0, 1, rng.randint(1, minimum)):
            check(plain, band, k, fixed)
            check(watch, band, k, changing)
            check(watch, identity, k, changing)


def count_work():
    # Test-only observation of calls. Counters never affect a returned value.
    items = tuple(range(8)) * 64
    backward = items[::-1]
    frames = (((), items), ((("unused", 2),), backward),
              ((("odd", 16),), backward), ((("odd", 16),), items))
    initial = (("odd", 0), ("even", 0), ("unused", 0))

    def parity(x, read):
        return x + read("odd" if x % 2 else "even")

    jobs = ((identity, ((), tuple(((), xs) for _, xs in frames)), 8),
            (parity, (initial, frames), 12))
    for score, payload, expected_calls in jobs:
        score_calls = post_calls = 0

        def counted(*args):
            nonlocal score_calls
            score_calls += 1
            return score(*args)

        def finish(raw):
            nonlocal post_calls
            post_calls += 1
            return raw

        assert run(counted, finish, 16, payload) == reference(score, identity, 16, payload)
        assert score_calls == post_calls == expected_calls


if __name__ == "__main__":
    edges()
    random_jobs()
    count_work()
    print("Passed edge cases, 80 randomized job pairs and both callback counts.")
