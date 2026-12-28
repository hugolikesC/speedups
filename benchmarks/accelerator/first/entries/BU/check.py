"""Differential tests for direct evaluation, run grouping and result reuse."""

from random import Random

from candidate import run


BIG = (1 << 211) + 73
INITIAL = (("switch", 0), ("low", -BIG), ("high", 17), ("offset", 5))


def plain(x):
    return x * x - 3 * x - BIG


def watched(x, read):
    if x % 7 == 0:
        return -x
    if (read("switch") + x) % 2:
        return x * read("high") - read("offset") - read("offset")
    return x + read("low")


def bucket(value):
    return (value % 11) - 5


def identity(value):
    return value


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for updates, items in frames:
        for name, value in updates:
            state[name] = value
        scores = []
        for x in items:
            raw = score(x, lambda name: state[name]) if initial else score(x)
            scores.append(post(raw))
        if k:
            ordered = sorted((-v, i) for i, v in enumerate(scores))
            answers.append(tuple(i for _, i in ordered[:k]))
        else:
            answers.append(tuple(scores))
    return tuple(answers)


def compare(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple for row in actual)
        assert all(type(x) is int for row in actual for x in row)
        assert actual == expected, (k, payload, expected, actual)


def fixed():
    for score, initial in ((plain, ()), (watched, INITIAL)):
        compare(score, bucket, (initial, ()), (0, 1))
        compare(score, identity, (initial, (((), ()), ((), (-BIG,)), ((), ()))), (0,))
        compare(score, identity, (initial, (((), (BIG,)),) * 2), (0, 1))
        run_a = (-13,) * 14 + (7,) * 4 + (9,) * 11 + (-13,) * 5
        run_b = (2,) * 3 + tuple(range(28)) + (3,) * 3
        rows = (tuple(range(34)), tuple(reversed(range(34))),
                run_a, run_a, run_b, (BIG,) * 34, (-3, 9) * 17,
                tuple(range(100, 134)), tuple(range(200, 234)))
        payload = (initial, tuple(((), row) for row in rows))
        for post in (bucket, identity):
            compare(score, post, payload, (0, 1, 2, 15, 33, 34))

    compare(identity, identity, ((), (((), (4, 7, 4)),)), (0, 1, 2, 3))
    ties = (5,) * 7 + (16,) * 8 + (0,) * 4 + (5,) * 9
    compare(identity, bucket, ((), (((), ties),)), range(len(ties) + 1))

    items = (1, -2, 7, BIG, 70, -BIG) * 6
    edits = ((), (("switch", 0),), (("offset", 5), ("low", 0), ("high", -9)),
             (("switch", 1),), (("low", BIG),), (("switch", 0), ("offset", BIG)))
    changes = (INITIAL, tuple((change, items) for change in edits))
    compare(watched, identity, changes, (0, 1, 3, 36))

    many = (-1, 1) * 16 + tuple(range(4100)) + (4099, BIG, BIG)
    compare(plain, bucket, ((), (((), many), ((), many[::-1]))), (0, 9))


def random_cases():
    rng = Random(1324)
    for t in range(90):
        initial, score = (INITIAL, watched) if t % 2 else ((), plain)
        frames = []
        items = ()
        for _ in range(rng.randint(1, 9)):
            edits = tuple((key, rng.randrange(-6, 7))
                          for key, _ in initial if rng.randrange(5) == 0)
            n = rng.randrange(1, 80)
            mode = rng.randrange(6)
            if mode == 0:
                items = (rng.randrange(-10, 11),) * n
            elif mode == 1:
                items = tuple(rng.sample(range(-250, 251), n))
            elif mode == 2:
                items = tuple(x for x in rng.choices((-BIG, -5, 1, 0, 3, BIG), k=4)
                              for _ in range(rng.randrange(3, 14)))
            elif mode == 3 and items:
                items = items[1:] + items[:1]
            elif mode != 4 or not items:
                items = tuple(rng.randrange(-5, 6) for _ in range(n))
            frames.append((edits, items))
        minimum = min(len(row) for _, row in frames)
        compare(score, bucket if t % 3 else identity, (initial, tuple(frames)),
                (0, 1, rng.randint(1, minimum), minimum))


if __name__ == "__main__":
    fixed()
    random_cases()
    print("Differential checks passed")
