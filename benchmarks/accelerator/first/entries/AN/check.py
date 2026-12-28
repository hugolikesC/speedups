"""Small, untimed differential checks for complete first-job answers."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        for name, replacement in changes:
            state[name] = replacement
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            ordered = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(ordered[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def compare(score, post, initial, frames):
    payload = initial, frames
    shortest = min((len(items) for _, items in frames), default=0)
    for k in sorted({0, min(1, shortest), min(3, shortest), shortest}):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple and len(actual) == len(frames)
        for i, reply in enumerate(actual):
            assert type(reply) is tuple and all(type(value) is int for value in reply)
            assert reply == expected[i], (k, i, reply, expected[i])


def identity(x):
    return x


def plain(x):
    return 5 * x - x * x


def bucket(value):
    return (value // 7) % 13 - 6


def watched(x, read):
    if x < 0:
        return -x
    if read("route") & 1:
        return x * read("right") + read("right")
    return read("left") - x


BIG = 1 << 213
INITIAL = (("route", 0), ("left", -6), ("right", BIG), ("idle", 9))


def fixed_cases():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), plain), (INITIAL, watched)):
        compare(score, identity, initial, ())
        compare(score, identity, initial, (((), ()),))
        compare(score, identity, initial, (((), (-BIG,)),))
        compare(score, identity, initial, (((), (-BIG, BIG, 0, 2, 2, -1)),))
    compare(watched, identity, INITIAL, (((("route", 1),), (BIG,) * 20),))
    assert run(watched, identity, 2, (INITIAL, ())) == ()

    hot = (4, 7, 4, -BIG, 0, 1, BIG, -3) * 10
    burst = tuple(range(80))
    other = tuple(range(90, 170))
    groups = (hot, burst, tuple(list(hot)), other, other[::-1], burst, hot,
              burst, burst[1:] + (0,), burst[::-1], hot, (1,) * 80)
    compare(plain, bucket, (), tuple(((), items) for items in groups))
    compare(identity, identity, (), tuple(((), items) for items in groups))
    compare(identity, bucket, (), (((), burst), ((), burst[::-1]),
                                   ((), burst[1:] + burst[:1]), ((), burst)))

    # A dormant field becomes active, then a changed field stops being read.
    frames = (
        ((), hot), ((("right", 13),), hot), ((("idle", 5),), burst),
        ((("left", -6),), hot), ((("route", 1),), hot),
        ((("right", -BIG), ("left", 30)), hot),
        ((("route", 3),), hot), ((("left", -21),), hot),
        ((("route", 0),), hot), ((("right", -1),), burst),
        ((("left", 6),), burst[::-1]), ((), hot),
    )
    compare(watched, identity, INITIAL, frames)
    compare(watched, bucket, INITIAL, frames)
    compare(watched, identity, INITIAL, (
        ((), (-3,) * 16), ((("route", 1),), (-3,) * 16),
        ((("right", 55),), ()), ((), hot), ((("right", 7),), ()), ((), hot),
    ))

    # More distinct keys than the table can retain, followed by rotated hits.
    long = (11,) * 64 + tuple(range(2200)) + (-1, -1)
    compare(identity, bucket, (), (((), long), ((), long[1:] + long[:1]),
                                  ((), (11,) + long[1:-1] + (BIG,))))


def random_cases():
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), plain), (INITIAL, watched)):
            for case in range(20):
                history = []
                frames = []
                for _ in range(rng.randint(2, 18)):
                    changes = tuple((name, rng.randint(-3, 3)) for name, _ in initial
                                    if rng.randrange(6) == 0)
                    if history and rng.randrange(3) == 0:
                        items = rng.choice(history)
                    else:
                        n = rng.randint(0 if case % 5 == 0 else 4, 90)
                        limit = rng.choice((2, 9, 30, 5000))
                        items = tuple(rng.randint(-limit, limit) for _ in range(n))
                        history.append(items)
                    frames.append((changes, items))
                compare(score, bucket if case % 2 else identity, initial, tuple(frames))


if __name__ == "__main__":
    fixed_cases()
    random_cases()
    print("Differential checks passed.")
