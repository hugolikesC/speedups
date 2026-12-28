"""Differential checks with fresh per-position evaluation."""

from random import Random

from candidate import run


def _direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for replacements, items in frames:
        for name, value in replacements:
            fields[name] = value
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            ordered = sorted(range(len(items)), key=lambda p: (-values[p], p))
            answers.append(tuple(ordered[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def _check(score, post, k, payload, hand=None):
    before = repr(payload)
    expected = _direct(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (k, payload, expected, actual)
    assert repr(payload) == before
    return sum(len(items) for _, items in payload[1])


def _identity(x):
    return x


def _choose(x, read):
    if x < 0:
        return x
    name = "shared" if x else ("right" if read("switch") else "left")
    return read(name) + read(name)


def _hand():
    total = 0
    total += _check(_identity, _identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    total += _check(_identity, _identity, 0, ((), ()), ())
    total += _check(_identity, _identity, 0, ((), (((), ()),)), ((),))
    total += _check(_identity, _identity, 1, ((), (((), (-5,)),)), ((0,),))
    initial = (("switch", 0), ("left", 7), ("right", 1), ("shared", 2))
    queue = (0, 1, 0, 1, 0, -1, 1, 0)
    frames = (
        ((("left", 1),), queue),
        ((("switch", 1),), queue),  # Same answers, different dependencies.
        ((("right", 5),), queue),
        ((("left", 1000),), queue),
        ((), (1,) * 8),
        ((("right", 2),), (1,) * 8),  # Expire a key absent from the batch.
        ((("shared", 2),), queue),
        ((("switch", 0), ("shared", 11)), queue),
    )
    top = ((1, 3), (1, 3), (0, 2), (0, 2), (0, 1), (0, 1), (0, 1), (0, 2))
    total += _check(_choose, _identity, 2, (initial, frames), top)
    total += _check(_choose, _identity, 0, (initial, frames))
    total += _check(_choose, _identity, 0, (initial, ()), ())
    total += _check(_choose, _identity, 0, (initial, (
        ((("switch", 1),), ()), ((("right", 13),), (0,)), ((), ()), ((), (0,)),
    )), ((), (26,), (), (26,)))
    huge = (1 << 1700) + 7
    data = (huge, -huge, -1, -2) * 128
    total += _check(_identity, _identity, 3, ((), (((), data),)), ((0, 4, 8),))
    return total


def _plain(x):
    return (x % 13) - x if x & 1 else x * 7


def _watched(x, read):
    if x % 5 == 0:
        return -x
    left = "a" if (read("switch") + x) % 2 else "b"
    value = read(left) + x
    if value > read("cut"):
        return value + read("bonus") - read("cut")
    if value == read("cut"):
        return read("equal")
    return value - read(left) // 3


def _post(x):
    return x // 5 if x < 11 else 3 - x % 4


def _job(rng, style, length, minimum):
    big = (1 << 384) + 9
    pool = (-big, -9, -2, -1, 0, 1, 2, 3, 4, 8, big)
    names = ("a", "b", "switch", "cut", "bonus", "equal") if style else ()
    initial = tuple((name, rng.randrange(-4, 5)) for name in names)
    state = dict(initial)
    frames = []
    for step in range(length):
        if style == 2:
            changed = rng.sample(names, rng.randrange(3))
        elif style == 3:
            changed = names
        elif style == 4:
            changed = rng.sample(names, rng.randrange(7))
        else:
            changed = ()
        changes = tuple((name, state[name] if rng.randrange(4) == 0 else rng.choice(pool))
                        for name in changed)
        state.update(changes)
        n = rng.randint(minimum, 40)
        choice = rng.randrange(6)
        if frames and choice < 2:
            prior = frames[-1][1]
            items = tuple(list(prior)) if choice else prior[::-1]
        elif choice == 2:
            start = -(n // 2)
            items = tuple(range(start, start + n))
        elif choice == 3:
            items = (rng.choice(pool),) * n
        else:
            items = tuple(rng.choice(pool) for _ in range(n))
        frames.append((changes, items))
    return initial, tuple(frames)


def main():
    total = _hand()
    checks = 0
    for seed in (1, 2):
        rng = Random(seed)
        for style in range(5):
            score = _watched if style else _plain
            for i in range(14):
                length = 1 if i < 2 else rng.randint(2, 12)
                job = _job(rng, style, length, rng.choice((0, 1, 6)))
                shortest = min(len(items) for _, items in job[1])
                for k in sorted({0, min(1, shortest), min(3, shortest), shortest}):
                    total += _check(score, _post, k, job)
                    checks += 1
    print("PASS", checks, "random comparisons plus hand checks,", total, "positions")


if __name__ == "__main__":
    main()
