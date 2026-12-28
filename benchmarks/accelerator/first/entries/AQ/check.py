"""Differential checks against fresh, ordered evaluation at all positions."""

from random import Random

from candidate import run


def _reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        if initial:
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        else:
            values = tuple(post(score(x)) for x in items)
        if k:
            positions = sorted(range(len(values)), key=lambda i: (-values[i], i))
            result.append(tuple(positions[:k]))
        else:
            result.append(values)
    return tuple(result)


def _check(score, post, k, payload):
    expected = _reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row)
               for row in actual)
    assert actual == expected, (k, payload, expected, actual)


def _identity(x):
    return x


def _plain(x):
    return x * (x - 3) - 37


def _watched(x, read):
    if x % 5 == 0:
        return x
    side = "east" if read("gate") % 2 else "west"
    level = read(side)
    if (level + x) % 3:
        return x - level + read("bias") - read(side)
    return x * level + read("gate")


def _band(value):
    return value // 7


_START = (("gate", 0), ("east", -2), ("west", 4), ("bias", 2), ("idle", 11))
_BIG = 2**240 + 9


def _examples():
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), _plain), (_START, _watched)):
        for k in (0, 1):
            _check(score, _band, k, (initial, ()))
            _check(score, _band, k, (initial, (((), (-_BIG,)),)))
        _check(score, _band, 0, (initial, (((), ()),)))
        for k in (1, 2, 4, 129):
            _check(score, _band, k, (initial, (((), (-11,) * 129),)))

    base = tuple(range(-40, 40))
    burst = tuple(range(110, 230))
    rotated = base[6:] + base[:6]
    patch = rotated[:-2] + (_BIG, -_BIG)
    frames = (
        ((), base), ((("idle", -6),), tuple(list(base))),
        ((), burst), ((), tuple(range(440, 490))), ((), base),
        ((("east", 0),), rotated), ((), patch),
        ((("gate", 1),), patch), ((("east", 3),), patch),
        ((("gate", 0),), patch), ((("bias", -_BIG),), patch),
        ((("gate", 1), ("east", 0), ("bias", 2)), rotated),
        ((("gate", 0), ("west", -7)), rotated),
    )
    for k in (0, 1, 2, 21):
        _check(_watched, _band, k, (_START, frames))
        _check(_plain, _band, k, ((), tuple(((), row) for _, row in frames)))
    _check(_watched, _band, 0, (_START, (
        ((), base), ((("gate", 1),), ()), ((), base),
        ((("gate", 0),), ()), ((), base),
    )))

    # Extend a retained key index beyond its limit, then probe it again.
    a = tuple(range(2050))
    b = a[:4] + tuple(range(5000, 7050))
    large = tuple(range(4200))
    _check(_identity, _identity, 3, ((), (
        ((), a), ((), b), ((), b[::-1]), ((), large), ((), a),
    )))


def _randomized():
    for seed in (1, 2):
        rng = Random(seed)
        domain = tuple(range(-20, 21)) + (_BIG, -_BIG, _BIG + 1)
        for initial, score in (((), _plain), (_START, _watched)):
            for k in (0, 1, 2, 7, 14):
                for _ in range(8):
                    frames = []
                    for step in range(12):
                        n = rng.randint(k, 91)
                        if step % 4 == 0:
                            items = tuple(rng.choice(domain) for _ in range(n))
                        elif step % 4 == 1:
                            items = tuple(rng.sample(range(-1200, 1201), n))
                        elif step % 4 == 2:
                            items = frames[-2][1]
                        else:
                            items = frames[-1][1][::-1]
                        changes = ()
                        if initial and rng.randrange(3):
                            edits = rng.sample(initial, rng.randint(1, len(initial)))
                            changes = tuple((name, rng.choice(domain + (value,)))
                                            for name, value in edits)
                        frames.append((changes, items))
                    _check(score, _band, k, (initial, tuple(frames)))


if __name__ == "__main__":
    _examples()
    _randomized()
    print("PASS")
