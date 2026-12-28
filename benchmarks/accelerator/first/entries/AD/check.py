"""Differential checks using per-position evaluation and an explicit tie rule."""

from random import Random

from candidate import run


BIG = (1 << 237) + 19


def _direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        results = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            results.append(post(raw))
        if k:
            order = sorted(range(len(results)), key=lambda i: (-results[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(results))
    return tuple(answers)


def _check(score, post, k, payload):
    expected = _direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    for i, (got, want) in enumerate(zip(actual, expected)):
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == want, (i, k, got, want)
    return actual


def _identity(x):
    return x


def _switch(x, read):
    if x < 0:
        return x
    if x == 0:
        return read("b" if read("select") else "a")
    return read(f"q{x}")


def _small():
    assert _check(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), _identity), ((("a", -BIG),), lambda x, read: x + read("a"))):
        for k in (0, 1):
            assert _check(score, _identity, k, (initial, ())) == ()
            _check(score, _identity, k, (initial, (((), (-BIG,)),)))
        _check(score, _identity, 0, (initial, (((), ()), ((), ()), ((), (1,)))))
    payload = ((("v", 3),), (((), (2,) * 20), ((("v", 5),), ()), ((), (2,) * 20)))
    assert _check(lambda x, read: x * read("v"), _identity, 0, payload)[2] == (10,) * 20


def _ordering():
    cases = (
        (8, 7, 9, 5, 6) + (1,) * 72,  # four leading keys cannot fill six places
        (0, 1, 2, -1, 4, 3, 5, 6, -BIG, BIG) * 8,
        (BIG, -BIG, BIG - 1, 0, -1) * 13,
        (-BIG,) * 31,
        tuple(range(49, -1, -1)),
    )
    for items in cases:
        for post in (_identity, lambda x: x // 3, lambda x: -BIG):
            for k in (0, 1, 6, len(items)):
                _check(_identity, post, k, ((), (((), items),)))


def _edits():
    initial = (("select", 0), ("a", 100), ("b", 109), ("q1", 90),
               ("q2", 80), ("q3", 70), ("q4", 60), ("q5", 50))
    slots = (5, 4, 0, 3, 1, 4, 0, 2, 2, 1, 3, 1, 4, 0, -1) * 5
    subset = tuple(x for x in slots if x != 3)
    frames = (
        ((), slots),
        ((("select", 1),), slots),  # dependency changes but the band stays equal
        ((("a", 999),), slots),
        ((("q4", 100),), slots),  # new tie before the old last winner
        ((("b", 30),), slots),
        ((("q4", 0), ("q5", 0)), slots),
        ((), subset),
        ((("q3", BIG),), subset),  # invalidate a currently absent key
        ((), slots),
        ((("q3", -BIG),), slots[::-1]),
        ((("select", 0),), slots[::-1]),
        (initial, slots),
    )
    for k in (0, 1, 3, 20):
        result = _check(_switch, lambda v: v // 10, k, (initial, frames))
        assert result[0] == result[1] == result[2] == result[-1]
        if k == 3:
            assert result[0] == (2, 6, 13)
            assert result[3] == (1, 2, 5)
            assert result[8] == (3, 10, 18)


def _watched(x, read):
    if x % 11 == 0:
        return x
    branch = read("route")
    field = f"f{(x + branch) % 6}"
    local = read(field)
    if local % 3:
        return read(field) + x - read("base")
    return local + read(f"f{(x - branch + local) % 6}")


def _random():
    rng = Random(73021)
    pool = (-BIG, -100, -17, -3, -2, -1, 0, 1, 2, 3, 8, 14, 23, 50, BIG)
    names = ("route", "base") + tuple(f"f{i}" for i in range(6))
    for watched in (False, True):
        score = _watched if watched else lambda x: x // 3
        for _ in range(7):
            state = {name: rng.choice(pool) for name in names} if watched else {}
            initial = tuple(state.items())
            frames = []
            for step in range(24):
                phase = step % 12
                if phase == 0:
                    items = tuple(rng.sample(range(-100, 100), 52))
                elif phase in (1, 7):
                    items = items[1:] + items[:1]
                elif phase == 2:
                    items = tuple(rng.choices(rng.sample(pool, 5), k=77))
                elif phase == 8:
                    items = tuple(rng.choices(pool, k=37))
                elif phase == 10:
                    items = tuple(rng.choices(pool, k=rng.randrange(6, 12)))
                elif phase == 11:
                    items = (rng.choice(pool),) * 50
                else:
                    items = tuple(list(items))

                changes = {}
                if watched and phase not in (0, 2, 11):
                    if phase == 6:
                        changes = state.copy()
                    else:
                        for name in rng.sample(names, 6 if phase == 9 else 1):
                            changes[name] = rng.choice(pool)
                state.update(changes)
                frames.append((tuple(changes.items()), items))
            payload = (initial, tuple(frames))
            for k in (0, 1, 3, 6):
                _check(score, lambda v: v // 7, k, payload)


if __name__ == "__main__":
    _small()
    _ordering()
    _edits()
    _random()
